"""Steps 6 & 8: Fast 1080x1920 Playwright Canvas Renderer + FFmpeg Encoder (GeoShorts v2 Engine)."""

import functools
import http.server
import json
import math
import os
import random
import re
import shutil
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from playwright.sync_api import sync_playwright  # type: ignore
except ImportError:
    sync_playwright = None

from .script_storyboard import enforce_visual_budget


def _resolve_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for cand in (
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"E:\ffmpeg\bin\ffmpeg.exe",
    ):
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(
        "ffmpeg was not found on PATH or standard folders. Install FFmpeg and add its bin folder to PATH."
    )


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def guess_type(self, path: Any) -> str:
        ctype = super().guess_type(path)
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            if "charset=" not in ctype.lower():
                return f"{ctype}; charset=utf-8"
        return ctype


def _start_local_server(directory: Path) -> Tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _drain_stderr(pipe: Any, sink: List[str]) -> None:
    try:
        for line in iter(pipe.readline, b""):
            sink.append(line.decode("utf-8", errors="ignore"))
            if len(sink) > 200:
                del sink[:100]
    except Exception:
        pass
    finally:
        try:
            pipe.close()
        except Exception:
            pass


def _normalize_caption_words(words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deterministic post-pass to clean punctuation spacing, decimals, and UTC tokens."""
    if not words:
        return []
    merged: List[Dict[str, Any]] = []
    i = 0
    n = len(words)
    while i < n:
        cur = dict(words[i])
        w0 = str(cur.get("word", "")).strip()
        w0_l = w0.lower()

        if i + 1 < n and w0_l in ("a", "p"):
            w1 = str(words[i + 1].get("word", "")).strip()
            if re.match(r"^\.?m\.?[,!?;:]?$", w1.lower()):
                suffix = re.sub(r"^\.?m\.?", "", w1)
                cur["word"] = f"{w0_l}.m.{suffix}"
                cur["end"] = float(words[i + 1]["end"])
                merged.append(cur)
                i += 2
                continue

        if i + 1 < n and re.match(r"^\$?\d+$", w0):
            w1 = str(words[i + 1].get("word", "")).strip()
            if re.match(r"^\.\d+[.,!?;:]?$", w1):
                cur["word"] = f"{w0}{w1}"
                cur["end"] = float(words[i + 1]["end"])
                merged.append(cur)
                i += 2
                continue

        if i + 1 < n and w0 == "$":
            w1 = str(words[i + 1].get("word", "")).strip()
            if re.match(r"^\d", w1):
                cur["word"] = f"${w1}"
                cur["end"] = float(words[i + 1]["end"])
                merged.append(cur)
                i += 2
                continue

        if i + 1 < n and re.match(r"^\d+$", w0):
            w1 = str(words[i + 1].get("word", "")).strip()
            if re.match(r"^,\d{3}[.,!?;:]?$", w1):
                cur["word"] = f"{w0}{w1}"
                cur["end"] = float(words[i + 1]["end"])
                merged.append(cur)
                i += 2
                continue

        w_clean = re.sub(r"\s+([.,!?;:])", r"\1", w0)
        w_clean = re.sub(r"(\d)\s+\.(\d)", r"\1.\2", w_clean)
        w_clean = re.sub(r"\$\s+(\d)", r"$\1", w_clean)
        w_clean = re.sub(r"\b(\d+)\s+,(\d{3})\b", r"\1,\2", w_clean)
        w_clean = re.sub(r"\b([ap])\s+\.m\.", r"\1.m.", w_clean, flags=re.IGNORECASE)
        cur["word"] = w_clean
        if cur["word"]:
            merged.append(cur)
        i += 1
    return merged


def _expand_captions_to_words(captions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Converts FULLPIPE chunked captions ({start, end, text}) into engine.html word timestamps."""
    word_events: List[Dict[str, Any]] = []
    for cap in captions or []:
        if "word" in cap:
            word_events.append({
                "word": str(cap["word"]),
                "start": float(cap["start"]),
                "end": float(cap["end"]),
            })
            continue
        text = str(cap.get("text") or "").strip()
        if not text:
            continue
        tokens = text.split()
        t0 = float(cap.get("start", 0.0))
        t1 = max(t0 + 0.1, float(cap.get("end", t0 + 0.5)))
        dur = t1 - t0
        weights = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", tok))) for tok in tokens]
        total_w = float(sum(weights))
        cursor = t0
        for tok, wt in zip(tokens, weights):
            seg = dur * (wt / total_w)
            word_events.append({
                "word": tok,
                "start": round(cursor, 3),
                "end": round(cursor + seg, 3),
            })
            cursor += seg
    return _normalize_caption_words(word_events)


def _clean_arrow_text(text: Any) -> str:
    return str(text or "").replace("->", "→").strip()


def _format_outro_title(title: str) -> str:
    words = [w for w in str(title or "").strip().split() if w]
    if len(words) <= 3:
        return " ".join(words)
    mid = (len(words) + 1) // 2
    return " ".join(words[:mid]) + "\n" + " ".join(words[mid:])


def _shape_to_geojson_feature(shape: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(shape, dict):
        return None
    if shape.get("type") == "Feature" and shape.get("geometry"):
        return shape
    if shape.get("type") in ("Polygon", "MultiPolygon") and shape.get("coordinates"):
        return {"type": "Feature", "properties": {}, "geometry": shape}
    polys = shape.get("polygons")
    if isinstance(polys, list) and polys:
        mp_coords = []
        for poly in polys:
            if not poly:
                continue
            if isinstance(poly[0], (list, tuple)) and poly[0] and isinstance(poly[0][0], (int, float)):
                mp_coords.append([poly])
            else:
                mp_coords.append(poly)
        if mp_coords:
            return {
                "type": "Feature",
                "properties": {"iso2": shape.get("iso2")},
                "geometry": {"type": "MultiPolygon", "coordinates": mp_coords},
            }
    return None


def _extract_ring_vertices(shape: Any) -> List[List[Tuple[float, float]]]:
    """Returns list of coordinate rings [[(lng, lat), ...]] from a shape dict."""
    if not isinstance(shape, dict):
        return []
    rings: List[List[Tuple[float, float]]] = []
    polys = shape.get("polygons")
    if isinstance(polys, list):
        for poly in polys:
            if not poly:
                continue
            if isinstance(poly[0], (list, tuple)) and poly[0] and isinstance(poly[0][0], (int, float)):
                rings.append([(float(p[0]), float(p[1])) for p in poly])
            elif isinstance(poly[0], (list, tuple)):
                for sub in poly:
                    if sub:
                        rings.append([(float(p[0]), float(p[1])) for p in sub])
    elif shape.get("geometry"):
        geom = shape["geometry"]
        coords = geom.get("coordinates") or []
        if geom.get("type") == "Polygon":
            for r in coords:
                rings.append([(float(p[0]), float(p[1])) for p in r])
        elif geom.get("type") == "MultiPolygon":
            for poly in coords:
                for r in poly:
                    rings.append([(float(p[0]), float(p[1])) for p in r])
    return rings


def _extract_shared_border_polyline(
    shape_a: Any,
    shape_b: Any,
    start_hint: Optional[List[float]] = None,
) -> List[List[float]]:
    """Extracts the curved shared boundary polyline between two GeoJSON/polygon shapes."""
    rings_a = _extract_ring_vertices(shape_a)
    rings_b = _extract_ring_vertices(shape_b)
    if not rings_a or not rings_b:
        return []
    pts_b = [pt for r in rings_b for pt in r]
    if not pts_b:
        return []

    best_chain: List[Tuple[float, float]] = []
    for thresh in (0.28, 0.55):
        thresh_sq = thresh * thresh
        # Walk each ring of shape_a in vertex order to preserve natural border curve!
        chains: List[List[Tuple[float, float]]] = []
        for r in rings_a:
            cur: List[Tuple[float, float]] = []
            for ax, ay in r:
                near = any((ax - bx) ** 2 + (ay - by) ** 2 <= thresh_sq for bx, by in pts_b)
                if near:
                    cur.append((ax, ay))
                else:
                    if len(cur) >= 3:
                        chains.append(cur)
                    cur = []
            if len(cur) >= 3:
                # Check wrap-around with first chain on same ring
                if chains and (cur[-1][0] - chains[0][0][0]) ** 2 + (cur[-1][1] - chains[0][0][1]) ** 2 <= 1.0:
                    chains[0] = cur + chains[0]
                else:
                    chains.append(cur)
        if chains:
            best_chain = max(chains, key=len)
            if len(best_chain) >= 4:
                break

    if len(best_chain) < 3:
        return []
    if start_hint and len(start_hint) >= 2:
        d_start = (best_chain[0][0] - start_hint[0]) ** 2 + (best_chain[0][1] - start_hint[1]) ** 2
        d_end = (best_chain[-1][0] - start_hint[0]) ** 2 + (best_chain[-1][1] - start_hint[1]) ** 2
        if d_end < d_start:
            best_chain = list(reversed(best_chain))
    return [[round(p[0], 5), round(p[1], 5)] for p in best_chain]


def _resolve_trigger_word_delay(
    item: Dict[str, Any],
    word_events: List[Dict[str, Any]],
    beat_start: float,
    beat_duration: float,
    default_delay: float = 0.15,
) -> float:
    max_delay = max(0.2, beat_duration - 1.8)
    if isinstance(item.get("atSec"), (int, float)):
        d = max(0.0, round(float(item["atSec"]) - beat_start, 3))
        return min(d, max_delay)
    tw = re.sub(r"[^a-z0-9 ]", "", str(item.get("triggerWord") or "").lower()).strip()
    if tw and word_events:
        first_tok = tw.split()[0]
        for w in word_events:
            w_clean = re.sub(r"[^a-z0-9]", "", str(w.get("word", "")).lower())
            if w_clean and (w_clean == first_tok or first_tok in w_clean):
                d = max(0.0, round(float(w["start"]) - beat_start, 3))
                return min(d, max_delay)
    return min(max(0.0, float(item.get("delay", default_delay))), max_delay)


def _load_unit_manifest(base_dir: Path) -> Dict[str, Any]:
    manifest_path = base_dir / "assets" / "units" / "manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return data.get("units") or {}
    except Exception:
        return {}


def _attach_unit_asset(item: Dict[str, Any], unit_key: str, unit_manifest: Dict[str, Any], base_dir: Path) -> None:
    if not unit_key:
        return
    units_dir = base_dir / "assets" / "units"
    meta = unit_manifest.get(unit_key) or {}
    if meta.get("sheet") and (units_dir / meta["sheet"]).exists():
        item.setdefault("imageSrc", f"/assets/units/{meta['sheet']}")
        item.setdefault("sheetFrames", int(meta.get("frames", 1)))
        item.setdefault("sheetFps", float(meta.get("fps", 15)))
        item.setdefault("orientation", meta.get("orientation", "side"))
        return
    fname = meta.get("file") or f"{unit_key}.png"
    if (units_dir / fname).exists():
        item.setdefault("imageSrc", f"/assets/units/{fname}")
        item.setdefault("orientation", meta.get("orientation", "side"))


def _resolve_flag_src(flag_code: Optional[str], base_dir: Path) -> Optional[str]:
    if not flag_code:
        return None
    code = re.sub(r"[^A-Za-z0-9_-]", "", str(flag_code).strip())
    if not code:
        return None
    flags_dir = base_dir / "assets" / "flags"
    if not flags_dir.exists():
        return None
    for cand in (f"{code.upper()}.svg", f"{code.lower()}.svg", f"{code.upper()}.png", f"{code.lower()}.png"):
        if (flags_dir / cand).exists():
            return f"assets/flags/{cand}"
    return None


def _project_to_v2_storyboard(
    project: Dict[str, Any],
    extra_shapes: Dict[str, Any],
    base_dir: Path,
    master_audio: Path,
    basemap: str = "satellite",
) -> Dict[str, Any]:
    """Adapts FULLPIPE's audio-timed project + extra_shapes into engine.html's v2 beat schema."""
    raw_scenes_by_id: Dict[str, Dict[str, Any]] = {}
    raw_scenes_list: List[Dict[str, Any]] = []
    raw_path = master_audio.parent / "storyboard_raw.json"
    if raw_path.exists():
        try:
            raw_sb = json.loads(raw_path.read_text(encoding="utf-8"))
            raw_scenes_list = raw_sb.get("scenes") or []
            for rsc in raw_scenes_list:
                if rsc.get("id"):
                    raw_scenes_by_id[str(rsc["id"])] = rsc
        except Exception:
            pass

    beats: List[Dict[str, Any]] = []
    scenes = project.get("scenes") or []
    unit_manifest = _load_unit_manifest(base_dir)
    for idx, sc in enumerate(scenes):
        sc_id = str(sc.get("id") or f"beat_{idx + 1:02d}")
        raw_sc = raw_scenes_by_id.get(sc_id) or (raw_scenes_list[idx] if idx < len(raw_scenes_list) else {})

        cam_s = dict(sc.get("cameraStart") or {"center": [0.0, 20.0], "zoom": 3.0, "bearing": 0.0})
        cam_e = dict(sc.get("cameraEnd") or cam_s)
        cam_s["center"] = [float(cam_s["center"][0]), float(cam_s["center"][1])]
        cam_e["center"] = [float(cam_e["center"][0]), float(cam_e["center"][1])]
        z_s = float(cam_s.get("zoom", 3.4))
        z_e = float(cam_e.get("zoom", z_s))
        pan_dist = ((cam_e["center"][0] - cam_s["center"][0]) ** 2 + (cam_e["center"][1] - cam_s["center"][1]) ** 2) ** 0.5
        if pan_dist < 1.0 and abs(z_e - z_s) < 0.45:
            z_e = round(max(2.05, z_s + (0.55 if idx % 2 == 0 else -0.5)), 3)
        cam_s["zoom"] = z_s
        cam_e["zoom"] = z_e

        tilt = sc.get("cameraTiltDeg", raw_sc.get("cameraTiltDeg"))
        p_start = sc.get("pitchStart", raw_sc.get("pitchStart"))
        p_end = sc.get("pitchEnd", raw_sc.get("pitchEnd"))
        if p_start is not None:
            cam_s["pitch"] = max(0.0, min(55.0, float(p_start)))
        elif tilt is not None:
            cam_s.setdefault("pitch", max(0.0, min(55.0, float(tilt))))
        else:
            cam_s.setdefault("pitch", 26.0)
        if p_end is not None:
            cam_e["pitch"] = max(0.0, min(55.0, float(p_end)))
        elif tilt is not None:
            cam_e.setdefault("pitch", max(0.0, min(55.0, float(tilt))))
        else:
            cam_e.setdefault("pitch", 32.0)

        b_start_deg = sc.get("bearingStart", raw_sc.get("bearingStart"))
        b_end_deg = sc.get("bearingEnd", raw_sc.get("bearingEnd"))
        if b_start_deg is not None:
            cam_s["bearing"] = max(-35.0, min(35.0, float(b_start_deg)))
        if b_end_deg is not None:
            cam_e["bearing"] = max(-35.0, min(35.0, float(b_end_deg)))

        parabolic_dip = float(sc.get("parabolicDip", raw_sc.get("parabolicDip", 0.0)) or 0.0)
        if parabolic_dip <= 0.0 and pan_dist > 5.0:
            parabolic_dip = round(min(0.75, pan_dist * 0.022), 3)

        highlights: List[Dict[str, Any]] = []
        for hl in sc.get("highlights") or []:
            c_key = hl.get("country", "")
            hl_out = dict(hl)
            shape = extra_shapes.get(c_key) if c_key else None
            if shape and not hl_out.get("geojson"):
                feat = _shape_to_geojson_feature(shape)
                if feat:
                    hl_out["geojson"] = feat
            if shape and isinstance(shape, dict) and shape.get("center") and not hl_out.get("centroid"):
                hl_out["centroid"] = shape["center"]
            if hl_out.get("flag") and not hl_out.get("flagSrc"):
                fsrc = _resolve_flag_src(hl_out.get("flag"), base_dir)
                if fsrc:
                    hl_out["flagSrc"] = fsrc
            if hl_out.get("badge"):
                hl_out["badge"] = _clean_arrow_text(hl_out["badge"])
            hl_out.setdefault("opacity", 0.68)
            hl_out.setdefault("flashReveal", True)
            highlights.append(hl_out)

        seen_texts = set()

        def _is_dup_text(txt: str) -> bool:
            norm = re.sub(r"\s+", " ", _clean_arrow_text(txt).lower()).strip()
            if not norm or norm in seen_texts:
                return True
            seen_texts.add(norm)
            return False

        labels: List[Dict[str, Any]] = []
        for lbl in list(sc.get("labels") or raw_sc.get("labels") or []):
            txt = _clean_arrow_text(lbl.get("text", ""))
            if txt and not _is_dup_text(txt):
                lbl_copy = dict(lbl)
                lbl_copy["text"] = txt
                labels.append(lbl_copy)
        for pl in sc.get("pills") or raw_sc.get("pills") or []:
            if isinstance(pl, dict) and pl.get("text"):
                txt = _clean_arrow_text(pl["text"])
                if not _is_dup_text(txt):
                    labels.append({
                        "style": "data_pill",
                        "text": txt,
                        "lon": pl.get("lng", pl.get("lon", cam_e["center"][0])),
                        "lat": pl.get("lat", cam_e["center"][1]),
                    })
        for co in sc.get("callouts") or []:
            txt = _clean_arrow_text(co.get("text", ""))
            if txt and not _is_dup_text(txt):
                ll = co.get("lngLat") or cam_e["center"]
                labels.append({"style": "data_pill", "text": txt, "lon": ll[0], "lat": ll[1]})
        if sc.get("pill") and isinstance(sc["pill"], dict) and sc["pill"].get("text"):
            txt = _clean_arrow_text(sc["pill"]["text"])
            if txt and not _is_dup_text(txt):
                labels.append({"style": "highlight_box", "text": txt, "lon": cam_e["center"][0], "lat": cam_e["center"][1]})
        elif isinstance(sc.get("pill"), str) and sc["pill"].strip():
            txt = _clean_arrow_text(sc["pill"])
            if txt and not _is_dup_text(txt):
                labels.append({"style": "highlight_box", "text": txt, "lon": cam_e["center"][0], "lat": cam_e["center"][1]})

        odometer_cards = list(sc.get("odometerCards") or raw_sc.get("odometerCards") or [])
        if not odometer_cards and sc.get("counters"):
            c0 = sc["counters"][0]
            odometer_cards.append({
                "label": c0.get("label", ""),
                "from": c0.get("from", 0),
                "to": c0.get("to", 100),
                "prefix": c0.get("prefix", ""),
                "suffix": c0.get("suffix", ""),
                "lon": cam_e["center"][0],
                "lat": cam_e["center"][1],
            })

        angled_stamps = list(sc.get("angledStamps") or raw_sc.get("angledStamps") or [])
        if not angled_stamps and sc.get("stamp") and isinstance(sc["stamp"], dict) and sc["stamp"].get("text"):
            angled_stamps.append({"text": sc["stamp"]["text"], "lon": cam_e["center"][0], "lat": cam_e["center"][1]})

        dynamic_texts = list(sc.get("dynamicTexts") or raw_sc.get("dynamicTexts") or [])
        if not dynamic_texts and sc.get("yearBanner") and isinstance(sc["yearBanner"], dict) and sc["yearBanner"].get("text"):
            dynamic_texts.append({"style": "era_serif", "text": sc["yearBanner"]["text"], "lon": cam_e["center"][0], "lat": cam_e["center"][1]})

        route_trackers = list(sc.get("routeTrackers") or raw_sc.get("routeTrackers") or [])
        if not route_trackers and sc.get("paths"):
            for pt in sc["paths"]:
                if pt.get("points"):
                    route_trackers.append({
                        "points": pt["points"],
                        "color": pt.get("color", "#38bdf8"),
                        "width": pt.get("width", 4),
                        "label": pt.get("label", ""),
                    })

        map_style = (
            sc.get("mapStyle")
            or raw_sc.get("mapStyle")
            or sc.get("style")
            or raw_sc.get("style")
            or ("parchment" if (sc.get("vintage") or raw_sc.get("vintage")) else "satellite")
        )

        b_start = float(sc.get("start", 0.0))
        b_end = float(sc.get("end", 1.5))
        b_dur = max(0.2, b_end - b_start)
        word_events = _expand_captions_to_words(sc.get("captions") or [])
        sfx_events = list(sc.get("sfxEvents") or raw_sc.get("sfxEvents") or [])

        def _attach_auto_sfx(delay_s: float, sfx_type: str) -> None:
            prog = max(0.0, min(0.95, delay_s / b_dur))
            if not any(abs(float(e.get("atProgress", -1)) - prog) < 0.08 for e in sfx_events):
                sfx_events.append({"type": sfx_type, "atProgress": round(prog, 3)})

        hl_countries = [hl.get("country", "") for hl in highlights if hl.get("country")]
        hl_badges = {hl.get("country", ""): hl.get("badge") for hl in highlights if hl.get("country") and hl.get("badge")}

        country_popouts = []
        for idx_p, cp in enumerate(list(sc.get("countryPopouts") or raw_sc.get("countryPopouts") or [])):
            cp_out = dict(cp)
            c_key = cp_out.get("country", "")
            shape = extra_shapes.get(c_key) if c_key else None
            if shape and not cp_out.get("geojson"):
                feat = _shape_to_geojson_feature(shape)
                if feat:
                    cp_out["geojson"] = feat
            if shape and isinstance(shape, dict) and shape.get("center") and not cp_out.get("centroid"):
                cp_out["centroid"] = shape["center"]
            if not cp_out.get("label") and c_key in hl_badges:
                cp_out["label"] = hl_badges[c_key]
            d = _resolve_trigger_word_delay(cp_out, word_events, b_start, b_dur, 0.2 + idx_p * 0.35)
            cp_out["delay"] = d
            _attach_auto_sfx(d, "pop")
            country_popouts.append(cp_out)

        border_traces = []
        for idx_b, bt in enumerate(list(sc.get("borderTraces") or raw_sc.get("borderTraces") or [])):
            bt_out = dict(bt)
            single_country = bt_out.get("country")
            pair = bt_out.get("countries") or (hl_countries[:2] if len(hl_countries) >= 2 else hl_countries[:1])
            pts = bt_out.get("points") or []
            if single_country and extra_shapes.get(single_country):
                rings = _extract_ring_vertices(extra_shapes[single_country])
                if rings:
                    outer = max(rings, key=len)
                    if len(outer) >= 4:
                        bt_out["points"] = [[round(p[0], 5), round(p[1], 5)] for p in outer] + [[round(outer[0][0], 5), round(outer[0][1], 5)]]
            elif len(pair) == 1 and len(pts) <= 10 and extra_shapes.get(pair[0]):
                rings = _extract_ring_vertices(extra_shapes[pair[0]])
                if rings:
                    outer = max(rings, key=len)
                    if len(outer) >= 4:
                        bt_out["points"] = [[round(p[0], 5), round(p[1], 5)] for p in outer] + [[round(outer[0][0], 5), round(outer[0][1], 5)]]
            elif len(pair) >= 2 and len(pts) <= 3:
                sa = extra_shapes.get(pair[0])
                sb = extra_shapes.get(pair[1])
                if sa and sb:
                    extracted = _extract_shared_border_polyline(sa, sb, start_hint=pts[0] if pts else None)
                    if len(extracted) >= 4:
                        bt_out["points"] = extracted
            d = _resolve_trigger_word_delay(bt_out, word_events, b_start, b_dur, 0.15 + idx_b * 0.3)
            bt_out["delay"] = d
            _attach_auto_sfx(d, "whoosh")
            border_traces.append(bt_out)

        zoom_loupes = []
        for idx_z, zl in enumerate(list(sc.get("zoomLoupes") or raw_sc.get("zoomLoupes") or [])):
            zl_out = dict(zl)
            d = _resolve_trigger_word_delay(zl_out, word_events, b_start, b_dur, 0.25 + idx_z * 0.3)
            zl_out["delay"] = d
            _attach_auto_sfx(d, "pop")
            zoom_loupes.append(zl_out)

        leader_callouts = []
        for idx_l, lc in enumerate(list(sc.get("leaderCallouts") or raw_sc.get("leaderCallouts") or [])):
            lc_out = dict(lc)
            if lc_out.get("text"):
                lc_out["text"] = _clean_arrow_text(lc_out["text"])
            d = _resolve_trigger_word_delay(lc_out, word_events, b_start, b_dur, 0.2 + idx_l * 0.35)
            lc_out["delay"] = d
            _attach_auto_sfx(d, "cash_ding" if any(c in str(lc_out.get("text", "")) for c in ("$", "€", "£")) else "pop")
            leader_callouts.append(lc_out)

        moving_units = []
        for idx_m, mu in enumerate(list(sc.get("movingUnits") or raw_sc.get("movingUnits") or [])):
            mu_out = dict(mu)
            u_type = str(mu_out.get("unit") or "plane")
            _attach_unit_asset(mu_out, u_type, unit_manifest, base_dir)
            d = _resolve_trigger_word_delay(mu_out, word_events, b_start, b_dur, 0.15 + idx_m * 0.3)
            mu_out["delay"] = d
            _attach_auto_sfx(d, "whoosh")
            moving_units.append(mu_out)

        hero_cutouts = []
        for idx_h, hc in enumerate(list(sc.get("heroCutouts") or raw_sc.get("heroCutouts") or [])):
            hc_out = dict(hc)
            u_type = str(hc_out.get("unit") or hc_out.get("type") or "")
            _attach_unit_asset(hc_out, u_type, unit_manifest, base_dir)
            d = _resolve_trigger_word_delay(hc_out, word_events, b_start, b_dur, 0.2 + idx_h * 0.3)
            hc_out["delay"] = d
            _attach_auto_sfx(d, "pop")
            hero_cutouts.append(hc_out)

        map_clusters = []
        for idx_c, mc in enumerate(list(sc.get("mapClusters") or raw_sc.get("mapClusters") or [])):
            mc_out = dict(mc)
            base_d = _resolve_trigger_word_delay(mc_out, word_events, b_start, b_dur, 0.15 + idx_c * 0.3)
            mc_out["delay"] = base_d
            resolved_items = []
            for j, it in enumerate(mc_out.get("items") or []):
                it_out = dict(it)
                if it_out.get("size") == "medium" or it_out.get("unit"):
                    _attach_unit_asset(it_out, str(it_out.get("unit") or it_out.get("type") or ""), unit_manifest, base_dir)
                it_d = _resolve_trigger_word_delay(it_out, word_events, b_start, b_dur, base_d + j * 0.25)
                it_out["delay"] = it_d
                _attach_auto_sfx(it_d, "pop")
                resolved_items.append(it_out)
            if resolved_items:
                mc_out["items"] = resolved_items
            else:
                _attach_auto_sfx(base_d, "pop")
            map_clusters.append(mc_out)

        blocked_arrows = []
        for idx_ba, ba in enumerate(list(sc.get("blockedArrows") or raw_sc.get("blockedArrows") or [])):
            ba_out = dict(ba)
            d = _resolve_trigger_word_delay(ba_out, word_events, b_start, b_dur, 0.15 + idx_ba * 0.25)
            ba_out["delay"] = d
            _attach_auto_sfx(d, "stamp_thud")
            blocked_arrows.append(ba_out)

        corridor_ribbons = []
        for idx_cr, cr in enumerate(list(sc.get("corridorRibbons") or raw_sc.get("corridorRibbons") or [])):
            cr_out = dict(cr)
            d = _resolve_trigger_word_delay(cr_out, word_events, b_start, b_dur, 0.15 + idx_cr * 0.25)
            cr_out["delay"] = d
            corridor_ribbons.append(cr_out)

        elevation_bars = []
        for idx_eb, eb in enumerate(list(sc.get("elevationBars") or raw_sc.get("elevationBars") or [])):
            eb_out = dict(eb)
            d = _resolve_trigger_word_delay(eb_out, word_events, b_start, b_dur, 0.15 + idx_eb * 0.25)
            eb_out["delay"] = d
            _attach_auto_sfx(d, "pop")
            elevation_bars.append(eb_out)

        # 0.15s Beat Entry Rule: ensure the earliest visual overlay on every beat triggers at <= 0.25s
        char_props_out = list(sc.get("characterProps") or raw_sc.get("characterProps") or [])
        speech_bubbles_out = list(sc.get("speechBubbles") or raw_sc.get("speechBubbles") or [])
        dyn_texts_out = list(dynamic_texts)
        for idx_dt, dt_item in enumerate(dyn_texts_out):
            if "triggerWord" in dt_item or "atSec" in dt_item:
                dt_item["delay"] = _resolve_trigger_word_delay(dt_item, word_events, b_start, b_dur, 0.15 + idx_dt * 0.25)
        for idx_cp, cp_item in enumerate(char_props_out):
            if "triggerWord" in cp_item or "atSec" in cp_item:
                cp_item["delay"] = _resolve_trigger_word_delay(cp_item, word_events, b_start, b_dur, 0.25 + idx_cp * 0.25)
        for idx_sb, sb_item in enumerate(speech_bubbles_out):
            if "triggerWord" in sb_item or "atSec" in sb_item:
                sb_item["delay"] = _resolve_trigger_word_delay(sb_item, word_events, b_start, b_dur, 0.20 + idx_sb * 0.25)

        entry_candidates = (
            country_popouts + border_traces + zoom_loupes + leader_callouts +
            moving_units + hero_cutouts + blocked_arrows + corridor_ribbons +
            elevation_bars + dyn_texts_out + char_props_out + speech_bubbles_out + labels
        )
        if entry_candidates:
            earliest = min(entry_candidates, key=lambda x: float(x.get("delay", 0.15)))
            if float(earliest.get("delay", 0.15)) > 0.25:
                earliest["delay"] = 0.15

        beats.append({
            "id": sc_id,
            "start": b_start,
            "end": b_end,
            "transitionDuration": float(sc.get("transitionDuration", raw_sc.get("transitionDuration", 0.45))),
            "pitchStart": cam_s.get("pitch"),
            "pitchEnd": cam_e.get("pitch"),
            "bearingStart": cam_s.get("bearing", 0.0),
            "bearingEnd": cam_e.get("bearing", 0.0),
            "parabolicDip": parabolic_dip,
            "mapBlur": float(sc.get("mapBlur", raw_sc.get("mapBlur", 0.0))),
            "mapStyle": map_style,
            "cameraStart": cam_s,
            "cameraEnd": cam_e,
            "cameraKeyframes": sc.get("cameraKeyframes") or raw_sc.get("cameraKeyframes"),
            "driftLon": float(sc.get("driftLon", raw_sc.get("driftLon", 0.45))),
            "driftLat": float(sc.get("driftLat", raw_sc.get("driftLat", 0.20))),
            "highlights": highlights,
            "arcs": list(sc.get("arcs") or raw_sc.get("arcs") or []),
            "measureLines": list(sc.get("measureLines") or raw_sc.get("measureLines") or []),
            "spotlightRings": list(sc.get("spotlightRings") or raw_sc.get("spotlightRings") or []),
            "routeTrackers": route_trackers,
            "statusBadges": list(sc.get("statusBadges") or raw_sc.get("statusBadges") or []),
            "angledStamps": angled_stamps,
            "burstPuffs": list(sc.get("burstPuffs") or raw_sc.get("burstPuffs") or []),
            "dynamicTexts": dyn_texts_out,
            "priceTags": list(sc.get("priceTags") or raw_sc.get("priceTags") or []),
            "flagSwaps": list(sc.get("flagSwaps") or raw_sc.get("flagSwaps") or []),
            "sketchAnnotates": list(sc.get("sketchAnnotates") or raw_sc.get("sketchAnnotates") or []),
            "odometerCards": odometer_cards,
            "flowTransfers": list(sc.get("flowTransfers") or raw_sc.get("flowTransfers") or []),
            "weatherFX": sc.get("weatherFX") if sc.get("weatherFX") is not None else raw_sc.get("weatherFX"),
            "spinClocks": list(sc.get("spinClocks") or raw_sc.get("spinClocks") or []),
            "characterProps": char_props_out,
            "speechBubbles": speech_bubbles_out,
            "blockedArrows": blocked_arrows,
            "corridorRibbons": corridor_ribbons,
            "elevationBars": elevation_bars,
            "lottieProps": list(sc.get("lottieProps") or raw_sc.get("lottieProps") or []),
            "hexBadges": list(sc.get("hexBadges") or raw_sc.get("hexBadges") or []),
            "cityRipples": list(sc.get("cityRipples") or raw_sc.get("cityRipples") or []),
            "mapPins": list(sc.get("mapPins") or raw_sc.get("mapPins") or []),
            "photoCallouts": list(sc.get("photoCallouts") or raw_sc.get("photoCallouts") or []),
            "labels": labels,
            "foregroundProp": sc.get("foregroundProp") or raw_sc.get("foregroundProp"),
            "props": list(sc.get("props") or raw_sc.get("props") or []),
            "cutaways": list(sc.get("cutaways") or raw_sc.get("cutaways") or []),
            "countryPopouts": country_popouts,
            "borderTraces": border_traces,
            "zoomLoupes": zoom_loupes,
            "leaderCallouts": leader_callouts,
            "movingUnits": moving_units,
            "heroCutouts": hero_cutouts,
            "mapClusters": map_clusters,
            "snapZoom": sc.get("snapZoom") or raw_sc.get("snapZoom"),
            "cameraShake": sc.get("cameraShake") or raw_sc.get("cameraShake"),
            "freezeGag": sc.get("freezeGag") or raw_sc.get("freezeGag"),
            "sfxEvents": sfx_events,
            "captions": word_events,
            "text": sc.get("narration") or raw_sc.get("narration") or "",
            "outroTitle": _format_outro_title(project.get("title", "")) if idx == len(scenes) - 1 else None,
        })

    v2_sb = {
        "title": project.get("title", "Untitled GeoShort"),
        "style_preset": "hybrid_signature",
        "duration_sec": float(project.get("duration", beats[-1]["end"] if beats else 12.0)),
        "basemap": basemap,
        "beats": beats,
    }
    return enforce_visual_budget(v2_sb)


def _ensure_micro_sfx_assets(base_dir: Path, sample_rate: int = 48000) -> Dict[str, Path]:
    """Ensures lightweight micro-SFX WAV clips exist in assets/sfx/ for viral-geo-editor cues."""
    sfx_dir = base_dir / "assets" / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    clips = ("pop", "whoosh", "stamp_thud", "cash_ding", "record_scratch")
    paths: Dict[str, Path] = {}

    for name in clips:
        p = sfx_dir / f"{name}.wav"
        paths[name] = p
        if p.exists() and p.stat().st_size > 100:
            continue
        rng = random.Random(42 + hash(name) % 997)
        samples: List[int] = []

        def push(val: float) -> None:
            samples.append(int(max(-0.98, min(0.98, val)) * 32767))

        if name == "pop":
            for i in range(int(sample_rate * 0.14)):
                t = i / sample_rate
                freq = 320.0 * ((760.0 / 320.0) ** min(1.0, t / 0.07))
                push(math.sin(2 * math.pi * freq * t) * min(1.0, t / 0.01) * math.exp(-t * 25.0) * 0.55)
        elif name == "whoosh":
            lp = 0.0
            for i in range(int(sample_rate * 0.35)):
                t = i / sample_rate
                lp = lp + 0.12 * (rng.uniform(-1.0, 1.0) - lp)
                push(lp * math.sin(math.pi * (t / 0.35)) * 0.6)
        elif name == "stamp_thud":
            for i in range(int(sample_rate * 0.28)):
                t = i / sample_rate
                freq = 160.0 * ((40.0 / 160.0) ** min(1.0, t / 0.18))
                push((math.sin(2 * math.pi * freq * t) * 0.8 + rng.uniform(-0.2, 0.2)) * math.exp(-t * 14.0) * 0.7)
        elif name == "cash_ding":
            for i in range(int(sample_rate * 0.45)):
                t = i / sample_rate
                sig = (math.sin(2 * math.pi * 1567.98 * t) + 0.6 * math.sin(2 * math.pi * 2093.0 * t)) * math.exp(-t * 8.0)
                push(sig * 0.42)
        elif name == "record_scratch":
            for i in range(int(sample_rate * 0.32)):
                t = i / sample_rate
                freq = 900.0 - 650.0 * (t / 0.32) + 180.0 * math.sin(2 * math.pi * 24.0 * t)
                push(math.sin(2 * math.pi * freq * t) * math.sin(math.pi * (t / 0.32)) * 0.5)

        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(b"".join(struct.pack("<hh", s, s) for s in samples))
    return paths


def _mix_sfx_events_audio(
    ffmpeg_exe: str,
    master_audio: Path,
    v2_storyboard: Dict[str, Any],
    base_dir: Path,
    tmp_dir: Path,
    log_fn: Optional[Any] = None,
) -> Path:
    """Mixes storyboard sfxEvents softly (-16dB) underneath master_audio without touching master_audio."""
    events: List[Tuple[float, str]] = []
    for beat in v2_storyboard.get("beats") or []:
        b_start = float(beat.get("start", 0.0))
        b_dur = max(0.2, float(beat.get("end", b_start + 1.0)) - b_start)
        for ev in beat.get("sfxEvents") or []:
            etype = str(ev.get("type", ""))
            if etype in ("pop", "whoosh", "stamp_thud", "cash_ding", "record_scratch"):
                ts = b_start + max(0.0, min(0.98, float(ev.get("atProgress", 0.2)))) * b_dur
                events.append((round(ts, 3), etype))
    if not events or not master_audio.exists():
        return master_audio

    sfx_paths = _ensure_micro_sfx_assets(base_dir)
    events = events[:18]
    out_wav = tmp_dir / "mixed_with_sfx.wav"
    cmd = [ffmpeg_exe, "-y", "-loglevel", "error", "-i", str(master_audio)]
    filters = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[voice]"]
    labels = ["[voice]"]
    for idx, (ts_s, etype) in enumerate(events, start=1):
        cmd.extend(["-i", str(sfx_paths[etype])])
        d_ms = max(0, int(ts_s * 1000))
        filters.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={d_ms}|{d_ms},volume=-16dB[s{idx}]")
        labels.append(f"[s{idx}]")
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0[out]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[out]", "-ar", "48000", "-ac", "2", str(out_wav)])
    subprocess.run(cmd, check=True)
    if log_fn:
        log_fn(f"  Mixed {len(events)} micro-SFX cues at -16dB under narration.")
    return out_wav


def _build_warmup_times(storyboard: Dict[str, Any]) -> List[float]:
    times: List[float] = []
    for beat in storyboard.get("beats", []):
        bs = float(beat["start"])
        be = float(beat["end"])
        times.extend([round(bs, 3), round((bs + be) * 0.5, 3), round(be, 3)])
    seen = set()
    unique: List[float] = []
    for t in times:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return unique or [0.0]


def render_episode_video(
    project: Dict[str, Any],
    extra_shapes: Dict[str, Any],
    master_audio: Path,
    output_video: Path,
    base_dir: Path,
    cfg: Dict[str, Any],
    video_format: str = "mp4",
    hero_frame_out: Optional[Path] = None,
    progress_cb: Optional[Callable[[str], None]] = None,
    log_fn: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Renders 1080x1920 @ 30fps CFR video from the GeoShorts v2 engine.html compositor
    using Playwright + FFmpeg image2pipe, muxed with the existing Inworld audio track.
    """
    if sync_playwright is None:
        raise RuntimeError(
            "playwright is not installed. Run: py -m pip install playwright && py -m playwright install chromium"
        )

    ffmpeg_exe = _resolve_ffmpeg()
    r_cfg = cfg.get("render") or {}
    width = int(r_cfg.get("width", 1080))
    height = int(r_cfg.get("height", 1920))
    fps = int(r_cfg.get("fps", 30))
    basemap = r_cfg.get("basemap", "satellite")
    max_zoom = int(r_cfg.get("tile_max_zoom", 12))
    warmup_ms = int(r_cfg.get("tile_warmup_timeout_ms", 10000))

    html_name = cfg.get("project", {}).get("html_engine", "src/engine.html")
    html_path = (base_dir / html_name).resolve()
    if not html_path.exists():
        raise FileNotFoundError(f"Visual engine missing: {html_path}")

    v2_storyboard = _project_to_v2_storyboard(
        project=project,
        extra_shapes=extra_shapes,
        base_dir=base_dir,
        master_audio=master_audio,
        basemap=basemap,
    )

    with tempfile.TemporaryDirectory() as sfx_tmp_dir:
        mux_audio = _mix_sfx_events_audio(
            ffmpeg_exe=ffmpeg_exe,
            master_audio=master_audio,
            v2_storyboard=v2_storyboard,
            base_dir=base_dir,
            tmp_dir=Path(sfx_tmp_dir),
            log_fn=log_fn,
        )

        httpd, port = _start_local_server(base_dir)
        rel_url = Path(html_name).as_posix().lstrip("/")
        url = f"http://127.0.0.1:{port}/{rel_url}?hd=1&headless=1&basemap={basemap}"

        launch_args = [
            "--autoplay-policy=no-user-gesture-required",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            "--enable-webgl",
        ]
        if sys.platform.startswith("linux"):
            launch_args.extend([
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--use-gl=angle",
                "--use-angle=swiftshader",
            ])

        page_errors: List[str] = []
        console_errors: List[str] = []

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=launch_args)
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                page.set_default_timeout(20000)

                page.on("pageerror", lambda exc: page_errors.append(str(exc)))
                page.on(
                    "console",
                    lambda msg: console_errors.append(f"[{msg.type}] {msg.text}")
                    if msg.type == "error"
                    else None,
                )

                page.goto(url, wait_until="load", timeout=25000)
                page.wait_for_function("() => Boolean(window.GeoShortsAutomation && window.maplibregl)", timeout=20000)

                page.evaluate(
                    "([sb, opts]) => window.GeoShortsAutomation.loadProject(sb, opts)",
                    [v2_storyboard, {"basemap": basemap, "maxZoom": max_zoom, "stylePreset": "hybrid_signature"}],
                )

                for wt in _build_warmup_times(v2_storyboard):
                    page.evaluate(
                        "([t, ms]) => window.GeoShortsAutomation.waitForTiles(t, ms)",
                        [wt, warmup_ms],
                    )

                total_frames = max(1, int(round(float(project["duration"]) * fps)))
                hero_idx = min(total_frames - 1, max(0, int(round(1.6 * fps))))
                output_video.parent.mkdir(parents=True, exist_ok=True)

                if video_format == "webm":
                    webm_crf = str(r_cfg.get("webm_crf", 26))
                    ffmpeg_cmd = [
                        ffmpeg_exe, "-y", "-loglevel", "error",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                        "-i", str(mux_audio),
                        "-c:v", "libvpx-vp9", "-crf", webm_crf, "-b:v", "0",
                        "-deadline", "realtime", "-cpu-used", "6",
                        "-pix_fmt", "yuv420p",
                        "-c:a", "libopus", "-b:a", "128k",
                        "-shortest", str(output_video),
                    ]
                else:
                    mp4_crf = str(r_cfg.get("mp4_crf", 20))
                    mp4_preset = str(r_cfg.get("mp4_preset", "ultrafast"))
                    mp4_abr = str(r_cfg.get("mp4_audio_bitrate", "192k"))
                    ffmpeg_cmd = [
                        ffmpeg_exe, "-y", "-loglevel", "error",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                        "-i", str(mux_audio),
                        "-c:v", "libx264", "-preset", mp4_preset, "-crf", mp4_crf,
                        "-fps_mode", "cfr",
                        "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", mp4_abr,
                        "-movflags", "+faststart",
                        "-shortest", str(output_video),
                    ]

                proc = subprocess.Popen(
                    ffmpeg_cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                )
                assert proc.stdin is not None
                err_lines: List[str] = []
                stderr_thread = threading.Thread(target=_drain_stderr, args=(proc.stderr, err_lines), daemon=True)
                stderr_thread.start()

                canvas_locator = page.locator("#stage")
                t_start_render = time.time()
                if log_fn:
                    log_fn(f"Rendering {total_frames} frames @ {fps}fps ({width}x{height} -> .{video_format})...")

                for f_idx in range(total_frames):
                    if proc.poll() is not None:
                        stderr_thread.join(timeout=2)
                        browser.close()
                        raise RuntimeError(f"FFmpeg exited early (code {proc.returncode}): {''.join(err_lines)[-500:]}")

                    t = f_idx / fps
                    page.evaluate("(t) => window.GeoShortsAutomation.renderAtTime(t)", t)
                    jpg_bytes = canvas_locator.screenshot(type="jpeg", quality=92)

                    try:
                        proc.stdin.write(jpg_bytes)
                    except OSError as pipe_err:
                        try:
                            proc.stdin.close()
                        except Exception:
                            pass
                        stderr_thread.join(timeout=2)
                        proc.wait()
                        browser.close()
                        raise RuntimeError(f"FFmpeg pipe error ({pipe_err}): {''.join(err_lines)[-500:]}")

                    if hero_frame_out is not None and f_idx == hero_idx:
                        hero_frame_out.parent.mkdir(parents=True, exist_ok=True)
                        hero_frame_out.write_bytes(jpg_bytes)

                    if f_idx % 30 == 0 or f_idx == total_frames - 1:
                        elapsed = time.time() - t_start_render
                        fps_actual = (f_idx + 1) / max(0.01, elapsed)
                        pct = int((f_idx + 1) / total_frames * 100)
                        msg = f"Rendering frame {f_idx + 1}/{total_frames} ({pct}%) [{fps_actual:.1f} fps]"
                        if log_fn:
                            log_fn(f"  {msg}")
                        if progress_cb:
                            progress_cb(msg)

                proc.stdin.close()
                ret = proc.wait()
                stderr_thread.join(timeout=3)
                browser.close()

                if ret != 0:
                    raise RuntimeError(f"FFmpeg encoding failed (exit {ret}): {''.join(err_lines)[-500:]}")

                if page_errors:
                    raise RuntimeError(f"Browser page errors during render: {page_errors}")

                return {
                    "mode": f"v2_hybrid_signature_{video_format}",
                    "width": width,
                    "height": height,
                    "fps": fps,
                    "frames": total_frames,
                    "console_errors": console_errors,
                    "page_errors": page_errors,
                }
        finally:
            httpd.shutdown()
            httpd.server_close()
