"""Step 7: Word-Timed Narration (Adam Voice), 12-Cue SFX Synthesizer, Music Ducking & -14 LUFS Mastering."""

import asyncio
import base64
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

try:
    import edge_tts  # type: ignore
except ImportError:
    edge_tts = None

DEFAULT_ELEVENLABS_VOICE_ID = "pNInz6obpgDQGcFmaJgB"  # Adam

SFX_TYPES = (
    "pop", "whoosh", "whip", "slam", "tick", "chime",
    "paper", "wind", "boom", "cricket", "buzz", "fanfare"
)


def _clean_text(val: Any) -> str:
    """Safely extracts plain display text (unwrapping dicts/lists) and strips code/markdown syntax."""
    if val is None:
        return ""
    if isinstance(val, dict):
        for k in ("text", "label", "title", "value", "year", "name", "content"):
            if val.get(k) not in (None, ""):
                return _clean_text(val[k])
        return ""
    if isinstance(val, (list, tuple)):
        parts = [_clean_text(x) for x in val]
        return " ".join(p for p in parts if p).strip()
    s = str(val)
    if re.search(r"['\"](?:text|label|color|atOffset)['\"]\s*:", s):
        m = re.search(r"['\"](?:text|label|title|value)['\"]\s*:\s*['\"]([^'\"]+)['\"]", s)
        s = m.group(1) if m else ""
    s = re.sub(r"```[\s\S]*?```", "", s)
    s = s.replace("```", "").replace("`", "")
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"[\{\}\[\]]", "", s)
    return " ".join(s.split()).strip()


def synthesize_sfx_wav(sfx_type: str, out_path: Path, sample_rate: int = 48000) -> None:
    """Synthesizes clean 48kHz studio foley cues matching the 5 reference videos."""
    stype = sfx_type if sfx_type in SFX_TYPES else "pop"
    rng = random.Random(101 + hash(stype) % 997)
    samples: List[int] = []

    def push(val: float) -> None:
        clamped = max(-0.98, min(0.98, val))
        samples.append(int(clamped * 32767))

    if stype == "pop":
        n = int(sample_rate * 0.16)
        phase = 0.0
        for i in range(n):
            t = i / sample_rate
            freq = 310.0 * ((740.0 / 310.0) ** min(1.0, t / 0.075))
            phase += 2.0 * math.pi * freq / sample_rate
            env = min(1.0, t / 0.012) * math.exp(-t * 24.0)
            push(math.sin(phase) * env * 0.50)

    elif stype == "tick":
        n = int(sample_rate * 0.08)
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 65.0)
            val = (math.sin(2 * math.pi * 1450 * t) * 0.6 + math.sin(2 * math.pi * 2900 * t) * 0.3) * env * 0.45
            push(val)

    elif stype in ("chime", "fanfare"):
        freqs = [523.25, 659.25, 783.99, 1046.5] if stype == "fanfare" else [587.33, 880.0]
        step = 0.075 if stype == "fanfare" else 0.06
        dur = 0.55 if stype == "fanfare" else 0.40
        n = int(sample_rate * dur)
        for i in range(n):
            t = i / sample_rate
            sig = 0.0
            for idx, f in enumerate(freqs):
                dt = t - idx * step
                if dt >= 0:
                    env = min(1.0, dt / 0.01) * math.exp(-dt * 6.5)
                    sig += math.sin(2 * math.pi * f * dt) * env
            push(sig * 0.25)

    elif stype in ("slam", "boom"):
        dur = 0.55 if stype == "boom" else 0.34
        n = int(sample_rate * dur)
        phase = 0.0
        lp = 0.0
        for i in range(n):
            t = i / sample_rate
            start_f = 125.0 if stype == "boom" else 175.0
            end_f = 32.0 if stype == "boom" else 42.0
            freq = start_f * ((end_f / start_f) ** min(1.0, t / (dur * 0.75)))
            phase += 2.0 * math.pi * freq / sample_rate
            tri = (2.0 / math.pi) * math.asin(math.sin(phase))
            noise = rng.uniform(-1.0, 1.0)
            lp = lp + 0.08 * (noise - lp)
            env = math.exp(-t * (6.0 if stype == "boom" else 11.0))
            push((tri * 0.75 + lp * 0.35) * env * 0.68)

    elif stype == "buzz":
        n = int(sample_rate * 0.28)
        for i in range(n):
            t = i / sample_rate
            env = min(1.0, t / 0.015) * math.exp(-t * 10.0)
            saw = 2.0 * ((t * 145.0) % 1.0) - 1.0
            push(saw * env * 0.38)

    elif stype == "cricket":
        n = int(sample_rate * 0.95)
        for i in range(n):
            t = i / sample_rate
            chirp_gate = 1.0 if ((t % 0.32) < 0.16) else 0.0
            pulse = 0.5 * (1.0 + math.sin(2 * math.pi * 38.0 * t))
            carrier = math.sin(2 * math.pi * 4350.0 * t)
            env = math.sin(math.pi * min(1.0, t / 0.95))
            push(carrier * pulse * chirp_gate * env * 0.26)

    elif stype == "paper":
        n = int(sample_rate * 0.32)
        prev = 0.0
        for i in range(n):
            t = i / sample_rate
            noise = rng.uniform(-1.0, 1.0)
            hp = noise - prev
            prev = noise * 0.85
            env = math.sin(math.pi * min(1.0, t / 0.32)) ** 1.3
            push(hp * env * 0.35)

    elif stype == "wind":
        n = int(sample_rate * 1.30)
        lp = 0.0
        for i in range(n):
            t = i / sample_rate
            frac = t / 1.30
            env = math.sin(math.pi * frac) ** 1.2
            noise = rng.uniform(-1.0, 1.0)
            lp = lp + 0.035 * (noise - lp)
            push(lp * env * 0.45)

    else:  # whoosh or whip
        dur = 0.34 if stype == "whip" else 0.95
        n = int(sample_rate * dur)
        lp = 0.0
        for i in range(n):
            t = i / sample_rate
            frac = t / dur
            env = math.sin(math.pi * frac) ** (1.2 if stype == "whip" else 1.6)
            alpha = (0.10 + 0.34 * math.sin(math.pi * frac)) if stype == "whip" else (0.04 + 0.18 * math.sin(math.pi * frac))
            noise = rng.uniform(-1.0, 1.0)
            lp = lp + alpha * (noise - lp)
            push(lp * env * (0.55 if stype == "whip" else 0.42))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def synthesize_music_bed_wav(mood: str, duration_sec: float, out_path: Path, sample_rate: int = 48000) -> None:
    """Generates a warm, unobtrusive rhythmic documentary marimba/bass bed if no custom MP3 is provided."""
    dur = max(4.0, duration_sec + 1.5)
    n = int(sample_rate * dur)
    bpm = 114.0 if mood == "curious" else (104.0 if mood == "tense" else 120.0)
    beat_dur = 60.0 / bpm
    step_dur = beat_dur / 2.0  # eighth-note pulse

    scales = {
        "curious": [261.63, 311.13, 392.00, 466.16, 392.00, 311.13, 349.23, 392.00],  # C minor pentatonic pulse
        "tense": [130.81, 138.59, 130.81, 155.56, 130.81, 138.59, 123.47, 130.81],    # Low suspense ostinato
        "triumph": [261.63, 329.63, 392.00, 523.25, 392.00, 440.00, 523.25, 659.25],  # Uplifting major arpeggio
    }
    notes = scales.get(mood, scales["curious"])
    samples: List[int] = []

    for i in range(n):
        t = i / sample_rate
        step_idx = int(t / step_dur)
        local_t = t - step_idx * step_dur
        note_f = notes[step_idx % len(notes)]
        pluck_env = math.exp(-local_t * 14.0)
        pluck = (math.sin(2 * math.pi * note_f * local_t) * 0.7 + math.sin(4 * math.pi * note_f * local_t) * 0.2) * pluck_env

        # Warm sub-bass pulse on beat 1 and 3
        bar_pos = t % (beat_dur * 4.0)
        bass_env = math.exp(-(bar_pos % (beat_dur * 2.0)) * 4.5)
        bass_f = notes[0] * 0.5
        bass = math.sin(2 * math.pi * bass_f * t) * bass_env * 0.55

        fade_in = min(1.0, t / 0.6)
        fade_out = min(1.0, max(0.0, (dur - t) / 0.8))
        val = (pluck * 0.28 + bass * 0.24) * fade_in * fade_out
        samples.append(int(max(-0.95, min(0.95, val)) * 32767))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return max(0.5, float(out))


async def _edge_tts_with_boundaries(text: str, voice: str, rate: str, out_mp3: Path) -> List[Dict[str, Any]]:
    if edge_tts is None:
        raise RuntimeError("edge-tts package is not installed. Run: py -m pip install edge-tts")

    candidates = [voice]
    if voice != "en-US-AndrewNeural":
        candidates.append("en-US-AndrewNeural")

    last_exc: Optional[Exception] = None
    for v_name in candidates:
        for attempt in range(1, 3):
            word_events: List[Dict[str, Any]] = []
            try:
                comm = edge_tts.Communicate(text, voice=v_name, rate=rate)
                audio_bytes = bytearray()
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        audio_bytes.extend(chunk["data"])
                    elif ctype == "WordBoundary":
                        start_s = float(chunk["offset"]) / 10_000_000.0
                        dur_s = float(chunk["duration"]) / 10_000_000.0
                        word_events.append({
                            "word": chunk["text"],
                            "start": start_s,
                            "end": start_s + max(0.05, dur_s),
                        })
                if not audio_bytes:
                    raise edge_tts.exceptions.NoAudioReceived("Empty audio stream returned")
                out_mp3.write_bytes(bytes(audio_bytes))
                return word_events
            except Exception as exc:
                last_exc = exc
                await asyncio.sleep(0.6 * attempt)

    raise RuntimeError(f"Edge-TTS failed for voices {candidates}: {last_exc}")


def _generate_scene_narration(
    text: str,
    out_mp3: Path,
    cfg: Dict[str, Any],
    log_fn: Optional[Any] = None,
) -> Tuple[str, List[Dict[str, Any]]]:
    nar_cfg = cfg.get("narration") or {}
    el_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    el_vid = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_ELEVENLABS_VOICE_ID
    prefer_el = bool(nar_cfg.get("prefer_elevenlabs", True))

    if prefer_el and el_key and el_vid:
        model_id = nar_cfg.get("elevenlabs_model", "eleven_flash_v2_5")
        payload = {
            "text": text,
            "model_id": model_id,
            "voice_settings": {
                "stability": float(nar_cfg.get("elevenlabs_stability", 0.45)),
                "similarity_boost": float(nar_cfg.get("elevenlabs_similarity", 0.78)),
            },
        }
        try:
            r = requests.post(
                f"[https://api.elevenlabs.io/v1/text-to-speech/](https://api.elevenlabs.io/v1/text-to-speech/){el_vid}/with-timestamps",
                headers={"xi-api-key": el_key, "Content-Type": "application/json"},
                json=payload,
                timeout=35,
            )
            if r.status_code == 200:
                body = r.json()
                out_mp3.write_bytes(base64.b64decode(body["audio_base64"]))
                al = body.get("alignment") or {}
                chars = al.get("characters") or []
                starts = al.get("character_start_times_seconds") or []
                ends = al.get("character_end_times_seconds") or []
                words: List[Dict[str, Any]] = []
                cur_w = ""
                ws = 0.0
                we = 0.0
                for ch, st, en in zip(chars, starts, ends):
                    if ch.isspace():
                        if cur_w:
                            words.append({"word": cur_w, "start": ws, "end": we})
                            cur_w = ""
                    else:
                        if not cur_w:
                            ws = float(st)
                        cur_w += ch
                        we = float(en)
                if cur_w:
                    words.append({"word": cur_w, "start": ws, "end": we})
                return f"ElevenLabs Adam ({el_vid})", words
            if log_fn:
                log_fn(f"  ElevenLabs HTTP {r.status_code}; falling back to Edge-TTS...")
        except Exception as exc:
            if log_fn:
                log_fn(f"  ElevenLabs error ({exc}); falling back to Edge-TTS...")

    voice = nar_cfg.get("edge_tts_voice", "en-US-AndrewNeural")
    rate = nar_cfg.get("edge_tts_rate", "+8%")
    words = asyncio.run(_edge_tts_with_boundaries(text, voice=voice, rate=rate, out_mp3=out_mp3))
    return f"Edge-TTS ({voice})", words


def build_word_synced_captions(
    narration: str,
    word_events: List[Dict[str, Any]],
    scene_start: float,
    spoken_end: float,
    highlight_phrase: str,
    max_chars: int = 34,
) -> List[Dict[str, Any]]:
    """Builds 2-4 word reference-style lower-third captions tightly locked to spoken word timings."""
    clean_hl = _clean_text(highlight_phrase)
    cleaned_words = [
        {
            "word": _clean_text(w.get("word", "")),
            "start": float(w.get("start", 0.0)),
            "end": float(w.get("end", 0.0)),
        }
        for w in (word_events or [])
        if _clean_text(w.get("word", ""))
    ]

    if cleaned_words:
        chunks: List[Dict[str, Any]] = []
        cur_words: List[Dict[str, Any]] = []
        for we in cleaned_words:
            candidate_txt = " ".join([x["word"] for x in cur_words] + [we["word"]]).strip()
            if cur_words and (len(cur_words) >= 4 or len(candidate_txt) > max_chars):
                c_start = round(scene_start + cur_words[0]["start"], 2)
                c_end = round(min(spoken_end, scene_start + cur_words[-1]["end"] + 0.10), 2)
                chunks.append({
                    "start": c_start,
                    "end": max(c_start + 0.15, c_end),
                    "text": " ".join(x["word"] for x in cur_words),
                    "highlight": clean_hl,
                })
                cur_words = [we]
            else:
                cur_words.append(we)
            if cur_words and re.search(r"[.!?,;:]$", we["word"]) and len(cur_words) >= 2:
                c_start = round(scene_start + cur_words[0]["start"], 2)
                c_end = round(min(spoken_end, scene_start + cur_words[-1]["end"] + 0.10), 2)
                chunks.append({
                    "start": c_start,
                    "end": max(c_start + 0.15, c_end),
                    "text": " ".join(x["word"] for x in cur_words),
                    "highlight": clean_hl,
                })
                cur_words = []
        if cur_words:
            c_start = round(scene_start + cur_words[0]["start"], 2)
            c_end = round(min(spoken_end, scene_start + cur_words[-1]["end"] + 0.10), 2)
            chunks.append({
                "start": c_start,
                "end": max(c_start + 0.15, c_end),
                "text": " ".join(x["word"] for x in cur_words),
                "highlight": clean_hl,
            })
        for i in range(len(chunks) - 1):
            if chunks[i]["end"] > chunks[i + 1]["start"]:
                chunks[i]["end"] = chunks[i + 1]["start"]
            elif chunks[i + 1]["start"] - chunks[i]["end"] <= 0.18:
                chunks[i]["end"] = chunks[i + 1]["start"]
        if chunks:
            return chunks

    # Fallback proportional grouping weighted by word length
    words = [w for w in _clean_text(narration).split() if w.strip()]
    if not words:
        return []
    groups: List[List[str]] = []
    cur: List[str] = []
    for w in words:
        cand = " ".join(cur + [w])
        if cur and (len(cur) >= 3 or len(cand) > max_chars):
            groups.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        groups.append(cur)

    weights = [max(3, sum(len(re.sub(r"[^A-Za-z0-9]", "", tok)) or 2 for tok in grp)) for grp in groups]
    total_w = float(sum(weights))
    avail_dur = max(0.5, spoken_end - scene_start)

    out: List[Dict[str, Any]] = []
    t_cursor = float(scene_start)
    for grp, wt in zip(groups, weights):
        seg_dur = avail_dur * (wt / total_w)
        st = round(t_cursor, 2)
        en = round(min(spoken_end, t_cursor + seg_dur), 2)
        out.append({
            "start": st,
            "end": max(st + 0.15, en),
            "text": " ".join(grp),
            "highlight": clean_hl,
        })
        t_cursor += seg_dur
    return out


def build_master_audio_and_timeline(
    storyboard: Dict[str, Any],
    base_dir: Path,
    work_dir: Path,
    out_master_audio: Path,
    cfg: Dict[str, Any],
    log_fn: Optional[Any] = None,
) -> Tuple[Dict[str, Any], str]:
    """
    Produces word-synced narration with zero dead-air gaps between scenes, mixes unlimited
    12-cue SFX + sidechain-ducked background music, and normalizes master audio to -14 LUFS.
    """
    aud_cfg = cfg.get("audio") or {}
    qc_cfg = cfg.get("quality_control") or {}
    sr = int(aud_cfg.get("sample_rate", 48000))
    max_cap_chars = int(qc_cfg.get("max_caption_chars", 36))

    scene_wavs: List[Path] = []
    timed_scenes: List[Dict[str, Any]] = []
    all_sfx: List[Tuple[float, str]] = []
    cursor = 0.0
    voice_used = "Edge-TTS"

    for idx, sc in enumerate(storyboard.get("scenes", [])):
        narration = _clean_text(sc.get("narration")) or _clean_text(sc.get("label")) or f"Scene {idx + 1}"
        raw_mp3 = work_dir / f"raw_{idx:02d}.mp3"
        voice_used, word_events = _generate_scene_narration(narration, raw_mp3, cfg, log_fn=log_fn)

        spoken_dur = probe_duration(raw_mp3)
        pad_wav = work_dir / f"pad_{idx:02d}.wav"
        # Trim trailing TTS silence only so word timings stay locked at t=0 with zero pause between scenes
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(raw_mp3),
                "-af", "areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-42dB,areverse",
                "-ar", str(sr), "-ac", "2",
                str(pad_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        total_scene_dur = probe_duration(pad_wav)
        scene_wavs.append(pad_wav)

        t_start = round(cursor, 2)
        t_end = round(cursor + total_scene_dur, 2)
        spoken_end = round(cursor + min(spoken_dur, total_scene_dur), 2)
        cursor += total_scene_dur

        scene_sfx: List[Dict[str, Any]] = []
        for s in sc.get("sfx") or []:
            off = float(s.get("atOffset", s.get("at", 0.1)))
            if off > total_scene_dur:
                off = max(0.05, off - t_start)
            ev_t = round(min(t_end - 0.1, t_start + max(0.0, off)), 2)
            scene_sfx.append({"at": ev_t, "type": s.get("type", "pop")})

        # Map relative offsets to absolute timeline timestamps for every visual layer
        highlights = []
        for h_idx, hl in enumerate(sc.get("highlights") or []):
            off = float(hl.get("atOffset", min(total_scene_dur * 0.45, 0.15 + h_idx * 0.55)))
            at_t = round(t_start + off, 2)
            highlights.append({
                "country": hl.get("country", ""),
                "style": hl.get("style", "solid"),
                "flag": hl.get("flag"),
                "color": hl.get("color", "#2563eb"),
                "glow": hl.get("glow", "#38bdf8"),
                "at": at_t,
                "badge": _clean_text(hl.get("badge")) or None,
                "badgeAt": round(at_t + 0.12, 2),
            })

        paths = []
        for p_idx, pt in enumerate(sc.get("paths") or []):
            off = float(pt.get("atOffset", 0.35 + p_idx * 0.4))
            p_start = round(t_start + off, 2)
            paths.append({
                "points": pt.get("points") or [],
                "color": pt.get("color", "#38bdf8"),
                "width": pt.get("width", 4),
                "dashed": bool(pt.get("dashed", False)),
                "label": _clean_text(pt.get("label", "")),
                "start": p_start,
                "end": round(min(t_end - 0.15, p_start + 1.4), 2),
            })

        arcs = []
        for a_idx, arc in enumerate(sc.get("arcs") or []):
            a_start = round(t_start + 0.3 + a_idx * 0.35, 2)
            arcs.append({
                "from": arc["from"],
                "to": arc["to"],
                "start": a_start,
                "end": round(min(t_end - 0.15, a_start + 1.8), 2),
                "color": arc.get("color", "#fbbf24"),
                "curve": arc.get("curve", 6.5),
            })

        callouts = []
        for c_idx, co in enumerate(sc.get("callouts") or []):
            c_start = round(t_start + float(co.get("atOffset", 0.6 + c_idx * 0.5)), 2)
            callouts.append({
                "lngLat": co.get("lngLat", sc["cameraEnd"]["center"]),
                "text": _clean_text(co.get("text", "")),
                "color": co.get("color", "#facc15"),
                "start": c_start,
                "end": t_end,
            })

        counters = []
        for k_idx, cnt in enumerate(sc.get("counters") or []):
            k_start = round(t_start + float(cnt.get("atOffset", 0.5 + k_idx * 0.5)), 2)
            counters.append({
                "label": _clean_text(cnt.get("label", "")),
                "from": float(cnt.get("from", 0)),
                "to": float(cnt.get("to", 100)),
                "prefix": _clean_text(cnt.get("prefix", "")),
                "suffix": _clean_text(cnt.get("suffix", "")),
                "start": k_start,
                "end": t_end,
            })

        icons = []
        for i_idx, ic in enumerate(sc.get("icons") or []):
            ic_start = round(t_start + float(ic.get("atOffset", 0.5 + i_idx * 0.55)), 2)
            icons.append({
                "emoji": ic.get("emoji", "📍"),
                "lngLat": ic.get("lngLat", sc["cameraEnd"]["center"]),
                "label": _clean_text(ic.get("label", "")),
                "start": ic_start,
                "end": t_end,
            })

        for ev in scene_sfx:
            all_sfx.append((ev["at"], ev["type"]))

        captions = build_word_synced_captions(
            narration=narration,
            word_events=word_events,
            scene_start=t_start,
            spoken_end=spoken_end,
            highlight_phrase=sc.get("highlight_phrase", ""),
            max_chars=max_cap_chars,
        )

        pill_txt = _clean_text(sc.get("pill"))
        stamp_txt = _clean_text(sc.get("stamp"))
        year_txt = _clean_text(sc.get("yearBanner"))
        wipe_txt = _clean_text(sc.get("titleWipe")) or None

        timed_scenes.append({
            "id": sc.get("id", f"scene_{idx + 1}"),
            "label": _clean_text(sc.get("label")) or f"{idx + 1}. Scene",
            "start": t_start,
            "end": t_end,
            "transitionIn": sc.get("transitionIn", "camera_flight"),
            "titleWipe": wipe_txt,
            "musicMood": sc.get("musicMood", "curious"),
            "cameraStart": sc["cameraStart"],
            "cameraEnd": sc["cameraEnd"],
            "parabolicDip": float(sc.get("parabolicDip", 0.0)),
            "vintage": bool(sc.get("vintage", False)),
            "highlights": highlights,
            "paths": paths,
            "arcs": arcs,
            "callouts": callouts,
            "counters": counters,
            "icons": icons,
            "characters": [],
            "chart": sc.get("chart"),
            "pill": {"start": round(t_start + 0.35, 2), "end": t_end, "text": pill_txt} if pill_txt else None,
            "stamp": {"at": round(t_start + min(0.8, total_scene_dur * 0.25), 2), "end": t_end, "text": stamp_txt} if stamp_txt else None,
            "yearBanner": {"start": round(t_start + 0.25, 2), "end": round(min(t_end, t_start + 2.6), 2), "text": year_txt} if year_txt else None,
            "sfx": scene_sfx,
            "captions": captions,
        })

    # 1. Concatenate scene voice tracks
    concat_txt = work_dir / "voice_concat.txt"
    concat_txt.write_text("\n".join(f"file '{w.as_posix()}'" for w in scene_wavs), encoding="utf-8")
    voice_full = work_dir / "voice_full.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-ar", str(sr), "-ac", "2", str(voice_full)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    total_duration = round(cursor, 2)

    # 2. Mix ALL SFX events in batches of 20 (no 24-event cap!)
    sfx_dir = base_dir / aud_cfg.get("sfx_dir", "assets/sfx")
    sfx_dir.mkdir(parents=True, exist_ok=True)
    sfx_cache: Dict[str, Path] = {}
    for stype in SFX_TYPES:
        p = sfx_dir / f"{stype}.wav"
        if not p.exists():
            synthesize_sfx_wav(stype, p, sample_rate=sr)
        sfx_cache[stype] = p

    sfx_bus = work_dir / "sfx_bus.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=stereo", "-t", str(total_duration), str(sfx_bus)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    sfx_gain = float(aud_cfg.get("sfx_gain_db", -6.0))
    batch_size = 20
    for b_start in range(0, len(all_sfx), batch_size):
        chunk = all_sfx[b_start : b_start + batch_size]
        next_bus = work_dir / f"sfx_bus_{b_start}.wav"
        cmd = ["ffmpeg", "-y", "-i", str(sfx_bus)]
        filters = ["[0:a]volume=1.0[b0]"]
        labels = ["[b0]"]
        for i, (ts_s, stype) in enumerate(chunk, start=1):
            cmd.extend(["-i", str(sfx_cache.get(stype, sfx_cache["pop"]))])
            d_ms = max(0, int(ts_s * 1000))
            filters.append(f"[{i}:a]aformat=channel_layouts=stereo,adelay={d_ms}|{d_ms},volume={sfx_gain}dB[s{i}]")
            labels.append(f"[s{i}]")
        filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0[out]")
        cmd.extend(["-filter_complex", ";".join(filters), "-map", "[out]", "-ar", str(sr), "-ac", "2", str(next_bus)])
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sfx_bus = next_bus

    # 3. Background music bed + sidechain ducking under voice
    pre_master = work_dir / "pre_master.wav"
    if aud_cfg.get("enable_background_music", True):
        music_dir = base_dir / aud_cfg.get("music_dir", "assets/music")
        music_dir.mkdir(parents=True, exist_ok=True)
        moods = [s.get("musicMood", "curious") for s in timed_scenes]
        primary_mood = max(set(moods), key=moods.count) if moods else "curious"
        custom_mp3 = music_dir / f"{primary_mood}.mp3"
        custom_wav = music_dir / f"{primary_mood}.wav"
        if custom_mp3.exists():
            music_src = custom_mp3
        elif custom_wav.exists():
            music_src = custom_wav
        else:
            music_src = music_dir / f"synth_{primary_mood}.wav"
            synthesize_music_bed_wav(primary_mood, total_duration, music_src, sample_rate=sr)

        music_db = float(aud_cfg.get("music_volume_under_voice_db", -19.0))
        fc = (
            f"[0:a]asplit=2[v_main][v_sc];"
            f"[1:a]aloop=loop=-1:size=2000000000,atrim=0:{total_duration},volume={music_db}dB[m_base];"
            f"[m_base][v_sc]sidechaincompress=threshold=0.02:ratio=6:attack=60:release=260[m_ducked];"
            f"[v_main][m_ducked][2:a]amix=inputs=3:duration=first:normalize=0[mix]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(voice_full),
                "-i", str(music_src),
                "-i", str(sfx_bus),
                "-filter_complex", fc,
                "-map", "[mix]",
                "-ar", str(sr), "-ac", "2",
                str(pre_master),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(voice_full),
                "-i", str(sfx_bus),
                "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[mix]",
                "-map", "[mix]",
                "-ar", str(sr), "-ac", "2",
                str(pre_master),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    # 4. EBU R128 loudness mastering (-14 LUFS, -1.0 dBTP true peak)
    target_i = float(aud_cfg.get("target_lufs", -14.0))
    target_tp = float(aud_cfg.get("target_true_peak_db", -1.0))
    target_lra = float(aud_cfg.get("target_lra", 11.0))
    out_master_audio.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(pre_master),
            "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}",
            "-ar", str(sr), "-ac", "2",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(out_master_audio),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    project = {
        "title": _clean_text(storyboard["topic"]),
        "preset": storyboard.get("preset", "hybrid"),
        "duration": total_duration,
        "scenes": timed_scenes,
    }
    if log_fn:
        log_fn(
            f"Master audio mastered to {target_i} LUFS ({voice_used} + ducked music + {len(all_sfx)} SFX, {total_duration}s)."
        )
    return project, voice_used