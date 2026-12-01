"""Step 9: Automated Quality Control & Self-Repair Validator."""

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def _parse_fps(rate_str: str) -> float:
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        d = float(den)
        return round(float(num) / d, 3) if d > 0 else 0.0
    return round(float(rate_str or 0), 3)


def run_quality_control(
    video_path: Path,
    storyboard: Dict[str, Any],
    extra_shapes: Dict[str, Any],
    cfg: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Audits resolution, aspect ratio, CFR frame rate, duration, A/V sync drift,
    black frames, silence gaps, audio loudness/clipping, GeoJSON completeness,
    and caption length safety.
    """
    qc_cfg = cfg.get("quality_control") or {}
    r_cfg = cfg.get("render") or {}
    exp_w = int(r_cfg.get("width", 1080))
    exp_h = int(r_cfg.get("height", 1920))
    exp_fps = float(r_cfg.get("fps", 30))

    issues: List[Dict[str, str]] = []
    metrics: Dict[str, Any] = {}

    if not video_path.exists() or video_path.stat().st_size < 10_000:
        return {
            "passed": False,
            "checked_at": datetime.now().isoformat(),
            "issues": [{"code": "MISSING_OR_EMPTY_FILE", "detail": f"Video file missing or too small: {video_path}"}],
            "metrics": {},
        }

    # 1. FFprobe stream inspection
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
            text=True,
        )
    )
    streams = probe.get("streams") or []
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if not v_stream:
        issues.append({"code": "NO_VIDEO_STREAM", "detail": "Container has no video stream."})
    if not a_stream:
        issues.append({"code": "NO_AUDIO_STREAM", "detail": "Container has no audio stream."})

    if v_stream:
        w = int(v_stream.get("width", 0))
        h = int(v_stream.get("height", 0))
        fps = _parse_fps(str(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0"))
        v_dur = float(v_stream.get("duration") or probe.get("format", {}).get("duration") or 0)
        metrics.update({"width": w, "height": h, "fps": fps, "video_duration_sec": round(v_dur, 3)})

        if w != exp_w or h != exp_h:
            issues.append({"code": "RESOLUTION_MISMATCH", "detail": f"Expected {exp_w}x{exp_h}, got {w}x{h}."})
        if abs(fps - exp_fps) > 0.5:
            issues.append({"code": "FPS_MISMATCH", "detail": f"Expected {exp_fps} fps, got {fps} fps."})

    if a_stream and v_stream:
        a_dur = float(a_stream.get("duration") or v_dur)
        drift = abs(v_dur - a_dur)
        expected_dur = float(storyboard.get("duration", v_dur))
        sb_drift = abs(v_dur - expected_dur)
        metrics.update({
            "audio_duration_sec": round(a_dur, 3),
            "av_sync_drift_sec": round(drift, 3),
            "storyboard_drift_sec": round(sb_drift, 3),
        })

        if v_dur < float(qc_cfg.get("min_duration_sec", 22.0)):
            issues.append({"code": "DURATION_TOO_SHORT", "detail": f"Duration {v_dur:.2f}s below minimum."})
        if v_dur > float(qc_cfg.get("max_duration_sec", 165.0)):
            issues.append({"code": "DURATION_TOO_LONG", "detail": f"Duration {v_dur:.2f}s exceeds Shorts limit."})
        if drift > float(qc_cfg.get("max_av_sync_drift_sec", 0.30)) or sb_drift > 0.5:
            issues.append({"code": "AV_SYNC_DRIFT", "detail": f"A/V drift={drift:.2f}s, storyboard drift={sb_drift:.2f}s."})

    # 2. Black frame detection
    black_proc = subprocess.run(
        ["ffmpeg", "-i", str(video_path), "-vf", "blackdetect=d=0.25:pix_th=0.10", "-an", "-f", "null", "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    black_durs = [float(x) for x in re.findall(r"black_duration:([0-9.]+)", black_proc.stderr)]
    max_black = max(black_durs) if black_durs else 0.0
    metrics["max_black_frame_sec"] = round(max_black, 3)
    if max_black > float(qc_cfg.get("max_black_frame_sec", 0.50)):
        issues.append({"code": "BLACK_FRAMES_DETECTED", "detail": f"Black segment of {max_black:.2f}s detected."})

    # 3. Audio volume, clipping & silence detection
    vol_proc = subprocess.run(
        ["ffmpeg", "-i", str(video_path), "-af", "volumedetect", "-vn", "-f", "null", "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    m_mean = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", vol_proc.stderr)
    m_max = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", vol_proc.stderr)
    mean_db = float(m_mean.group(1)) if m_mean else -99.0
    max_db = float(m_max.group(1)) if m_max else -99.0
    metrics.update({"mean_volume_db": mean_db, "max_volume_db": max_db})

    if mean_db < float(qc_cfg.get("min_mean_volume_db", -38.0)):
        issues.append({"code": "AUDIO_TOO_QUIET_OR_MISSING", "detail": f"Mean volume {mean_db} dB is too low."})
    if max_db > float(qc_cfg.get("max_peak_db", -0.15)):
        issues.append({"code": "AUDIO_CLIPPING", "detail": f"Max peak {max_db} dB risks clipping."})

    sil_proc = subprocess.run(
        ["ffmpeg", "-i", str(video_path), "-af", "silencedetect=noise=-42dB:d=1.5", "-vn", "-f", "null", "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    sil_durs = [float(x) for x in re.findall(r"silence_duration:\s*([0-9.]+)", sil_proc.stderr)]
    max_sil = max(sil_durs) if sil_durs else 0.0
    metrics["max_silence_sec"] = round(max_sil, 3)
    if max_sil > float(qc_cfg.get("max_silence_sec", 2.60)):
        issues.append({"code": "UNEXPECTED_SILENCE_GAP", "detail": f"Silence gap of {max_sil:.2f}s exceeds threshold."})

    # 4. Storyboard asset & caption bounds validation
    max_chars = int(qc_cfg.get("max_caption_chars", 36))
    missing_shapes: List[str] = []
    long_captions: List[str] = []
    for sc in storyboard.get("scenes", []):
        for hl in sc.get("highlights") or []:
            c = hl.get("country", "")
            if c and c not in extra_shapes:
                missing_shapes.append(c)
        for cap in sc.get("captions") or []:
            txt = cap.get("text", "")
            if len(txt) > max_chars + 8:
                long_captions.append(txt)

    metrics["missing_geojson_shapes"] = sorted(set(missing_shapes))
    metrics["long_caption_count"] = len(long_captions)
    if long_captions:
        issues.append({"code": "CAPTION_OVERFLOW_RISK", "detail": f"{len(long_captions)} caption chunks exceed safe length."})

    return {
        "passed": len(issues) == 0,
        "checked_at": datetime.now().isoformat(),
        "issues": issues,
        "metrics": metrics,
    }


def auto_repair_storyboard(storyboard: Dict[str, Any], qc_report: Dict[str, Any], cfg: Dict[str, Any]) -> bool:
    """Applies deterministic fixes for caption overflow or timing anomalies before re-render."""
    codes = {i["code"] for i in qc_report.get("issues", [])}
    repaired = False
    max_chars = int(cfg.get("quality_control", {}).get("max_caption_chars", 36))

    if "CAPTION_OVERFLOW_RISK" in codes:
        for sc in storyboard.get("scenes", []):
            new_caps = []
            for cap in sc.get("captions") or []:
                words = cap.get("text", "").split()
                if len(words) <= 3:
                    new_caps.append(cap)
                    continue
                mid = len(words) // 2
                t0, t1 = float(cap["start"]), float(cap["end"])
                tm = round((t0 + t1) / 2.0, 2)
                new_caps.append({"start": t0, "end": tm, "text": " ".join(words[:mid])[:max_chars], "highlight": cap.get("highlight", "")})
                new_caps.append({"start": tm, "end": t1, "text": " ".join(words[mid:])[:max_chars], "highlight": cap.get("highlight", "")})
            sc["captions"] = new_caps
        repaired = True

    if any(c in codes for c in ("AUDIO_CLIPPING", "AUDIO_TOO_QUIET_OR_MISSING", "AV_SYNC_DRIFT", "BLACK_FRAMES_DETECTED")):
        repaired = True

    return repaired
