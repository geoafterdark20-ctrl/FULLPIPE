"""Steps 3 & 4: Reference-Blueprint Script & Scene-by-Scene Storyboard Engine."""

import json
import os
import re
import socket
import time
from typing import Any, Dict, List, Optional

import requests
import urllib3.util.connection as urllib3_cn

from .config_loader import get_preset

# Force IPv4 globally to prevent Windows IPv6 TLS handshake stalls
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

# Rich 8-scene blueprint-calibrated offline storyboards with gapless continuous pacing
OFFLINE_BLUEPRINT_STORYBOARDS: Dict[str, Dict[str, Any]] = {
    "lesotho": {
        "topic": "Why Lesotho Is Trapped Inside South Africa",
        "preset": "hybrid",
        "youtube_title": "Why An Entire Country Is 100% Trapped Inside South Africa 🤯 #Shorts",
        "youtube_description": (
            "Lesotho is a high-altitude mountain kingdom completely surrounded by South Africa. "
            "Here is the 19th-century history behind one of the world's strangest borders! "
            "#geography #maps #history #lesotho #shorts"
        ),
        "tags": ["geography", "lesotho", "south africa", "enclave", "maps", "history", "shorts"],
        "scenes": [
            {
                "id": "scene_1",
                "label": "1. Paradox Hook",
                "narration": "Look closely at South Africa. There is a whole country trapped right inside it.",
                "highlight_phrase": "trapped right inside",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [19.5, -27.2], "zoom": 2.3, "bearing": -4},
                "cameraEnd": {"center": [26.6, -29.3], "zoom": 4.5, "bearing": 3},
                "parabolicDip": 0.35,
                "vintage": False,
                "highlights": [
                    {"country": "south_africa", "style": "solid", "color": "#15803d", "glow": "#4ade80", "badge": "SOUTH AFRICA", "atOffset": 0.2},
                    {"country": "lesotho", "style": "solid", "color": "#2563eb", "glow": "#38bdf8", "badge": "LESOTHO", "atOffset": 1.35},
                ],
                "callouts": [
                    {"lngLat": [29.2, -28.3], "text": "100% Inside", "color": "#facc15", "atOffset": 1.85}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whoosh"},
                    {"atOffset": 0.2, "type": "pop"},
                    {"atOffset": 1.35, "type": "pop"},
                ],
            },
            {
                "id": "scene_2",
                "label": "2. Rare Enclave",
                "narration": "Every single kilometer of its border touches South Africa. How did it survive?",
                "highlight_phrase": "How did it survive?",
                "pauseAfterSec": 0.0,
                "transitionIn": "whip_pan",
                "musicMood": "curious",
                "cameraStart": {"center": [23.5, -30.6], "zoom": 3.4, "bearing": 4},
                "cameraEnd": {"center": [28.23, -29.61], "zoom": 5.5, "bearing": -2},
                "parabolicDip": 0.3,
                "vintage": False,
                "highlights": [
                    {"country": "south_africa", "style": "hatched", "color": "#166534", "glow": "#4ade80", "atOffset": 0.1},
                    {"country": "lesotho", "style": "flag", "flag": "LS", "glow": "#38bdf8", "badge": "LESOTHO", "atOffset": 0.4},
                ],
                "counters": [
                    {"label": "Neighboring Countries", "from": 5, "to": 1, "suffix": "", "atOffset": 0.8}
                ],
                "sfx": [
                    {"atOffset": 0.08, "type": "whip"},
                    {"atOffset": 0.4, "type": "chime"},
                    {"atOffset": 0.8, "type": "tick"},
                ],
            },
            {
                "id": "scene_3",
                "label": "3. 1822 Mountain Refuge",
                "narration": "In 1822, King Moshoeshoe united clans high in the Maloti Mountains.",
                "highlight_phrase": "Maloti Mountains.",
                "pauseAfterSec": 0.0,
                "transitionIn": "map_dissolve",
                "musicMood": "curious",
                "cameraStart": {"center": [27.0, -29.0], "zoom": 4.5, "bearing": -3},
                "cameraEnd": {"center": [28.3, -29.5], "zoom": 5.6, "bearing": 3},
                "parabolicDip": 0.0,
                "vintage": True,
                "highlights": [
                    {"country": "lesotho", "style": "solid", "color": "#1d4ed8", "glow": "#60a5fa", "badge": "MALOTI REFUGE", "atOffset": 0.2},
                ],
                "yearBanner": "1822",
                "icons": [
                    {"emoji": "⛰️", "lngLat": [26.4, -28.5], "label": "Highland Shield", "atOffset": 1.0}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "paper"},
                    {"atOffset": 0.2, "type": "pop"},
                    {"atOffset": 1.0, "type": "pop"},
                ],
            },
            {
                "id": "scene_4",
                "label": "4. Highland Elevation",
                "narration": "It is the only independent state on Earth completely above one thousand meters.",
                "highlight_phrase": "above one thousand meters.",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [28.3, -29.5], "zoom": 5.6, "bearing": 3},
                "cameraEnd": {"center": [27.5, -29.7], "zoom": 4.7, "bearing": -3},
                "parabolicDip": 0.2,
                "vintage": True,
                "highlights": [
                    {"country": "lesotho", "style": "solid", "color": "#1e40af", "glow": "#93c5fd", "badge": "ABOVE 1,000M", "atOffset": 0.2},
                ],
                "counters": [
                    {"label": "Lowest Elevation", "from": 0, "to": 1400, "suffix": " m", "atOffset": 0.65}
                ],
                "sfx": [
                    {"atOffset": 0.2, "type": "pop"},
                    {"atOffset": 0.65, "type": "tick"},
                ],
            },
            {
                "id": "scene_5",
                "label": "5. Neighboring Wars",
                "narration": "In the 1850s and 60s, Boer settlers pushed into the lowlands and claimed valleys.",
                "highlight_phrase": "claimed valleys.",
                "pauseAfterSec": 0.0,
                "transitionIn": "whip_pan",
                "musicMood": "tense",
                "cameraStart": {"center": [27.5, -29.7], "zoom": 4.7, "bearing": -3},
                "cameraEnd": {"center": [25.4, -28.8], "zoom": 3.7, "bearing": 4},
                "parabolicDip": 0.3,
                "vintage": True,
                "highlights": [
                    {"country": "south_africa", "style": "hatched", "color": "#b45309", "glow": "#f59e0b", "badge": "BOER PRESSURE", "atOffset": 0.3},
                    {"country": "lesotho", "style": "solid", "color": "#2563eb", "glow": "#60a5fa", "atOffset": 0.15},
                ],
                "arcs": [
                    {"from": [25.0, -28.6], "to": [27.6, -29.5], "color": "#ef4444", "curve": 1.5}
                ],
                "sfx": [
                    {"atOffset": 0.08, "type": "whip"},
                    {"atOffset": 0.3, "type": "wind"},
                ],
            },
            {
                "id": "scene_6",
                "label": "6. British Protection 1868",
                "narration": "Facing conquest, Moshoeshoe sought British protection, becoming Basutoland in 1868.",
                "highlight_phrase": "Basutoland in 1868.",
                "pauseAfterSec": 0.0,
                "transitionIn": "title_wipe",
                "titleWipe": "1868",
                "musicMood": "tense",
                "cameraStart": {"center": [25.4, -28.8], "zoom": 3.7, "bearing": 4},
                "cameraEnd": {"center": [27.4, -29.4], "zoom": 4.8, "bearing": -2},
                "parabolicDip": 0.0,
                "vintage": True,
                "highlights": [
                    {"country": "lesotho", "style": "solid", "color": "#2563eb", "glow": "#fbbf24", "badge": "BASUTOLAND", "atOffset": 0.3},
                ],
                "stamp": "PROTECTED",
                "sfx": [
                    {"atOffset": 0.05, "type": "whoosh"},
                    {"atOffset": 0.85, "type": "slam"},
                ],
            },
            {
                "id": "scene_7",
                "label": "7. 1910 Union Split",
                "narration": "When neighbors united into South Africa in 1910, Britain kept Basutoland separate.",
                "highlight_phrase": "kept Basutoland separate.",
                "pauseAfterSec": 0.0,
                "transitionIn": "map_dissolve",
                "musicMood": "triumph",
                "cameraStart": {"center": [27.4, -29.4], "zoom": 4.8, "bearing": -2},
                "cameraEnd": {"center": [24.0, -28.5], "zoom": 3.2, "bearing": 2},
                "parabolicDip": 0.45,
                "vintage": False,
                "highlights": [
                    {"country": "south_africa", "style": "solid", "color": "#15803d", "glow": "#4ade80", "badge": "SOUTH AFRICA", "atOffset": 0.25},
                    {"country": "lesotho", "style": "solid", "color": "#2563eb", "glow": "#facc15", "atOffset": 0.75},
                ],
                "sfx": [
                    {"atOffset": 0.25, "type": "pop"},
                    {"atOffset": 0.75, "type": "chime"},
                ],
            },
            {
                "id": "scene_8",
                "label": "8. Modern Enclave Payoff",
                "narration": "Independence in 1966 left one of just three enclaved countries on Earth.",
                "highlight_phrase": "three enclaved countries",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "triumph",
                "cameraStart": {"center": [24.0, -28.5], "zoom": 3.2, "bearing": 2},
                "cameraEnd": {"center": [28.23, -29.61], "zoom": 5.7, "bearing": -2},
                "parabolicDip": 0.25,
                "vintage": False,
                "highlights": [
                    {"country": "south_africa", "style": "solid", "color": "#15803d", "glow": "#4ade80", "atOffset": 0.15},
                    {"country": "lesotho", "style": "flag", "flag": "LS", "glow": "#38bdf8", "badge": "LESOTHO (1966)", "atOffset": 0.45},
                ],
                "pill": "1 of Only 3 Enclaves on Earth",
                "sfx": [
                    {"atOffset": 0.45, "type": "fanfare"},
                    {"atOffset": 1.0, "type": "pop"},
                ],
            },
        ],
    },
    "alaska": {
        "topic": "Why Russia Sold Alaska To The US",
        "preset": "hybrid",
        "youtube_title": "Why Russia Sold Alaska For Just 2 Cents An Acre 🤯 #Shorts",
        "youtube_description": (
            "In 1867, the Russian Empire sold 1.5 million square kilometers of Alaska to the United States "
            "for $7.2 million. Here is the geopolitical story behind history's biggest real-estate deal! "
            "#geography #alaska #russia #history #shorts"
        ),
        "tags": ["geography", "alaska", "russia", "usa", "history", "maps", "shorts"],
        "scenes": [
            {
                "id": "scene_1",
                "label": "1. Russian America Hook",
                "narration": "For over a century, the largest state in America actually belonged to the Russian Empire.",
                "highlight_phrase": "Russian Empire.",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [-156.0, 62.5], "zoom": 2.3, "bearing": 0},
                "cameraEnd": {"center": [-152.2, 64.2], "zoom": 3.2, "bearing": -3},
                "parabolicDip": 0.0,
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#dc2626", "glow": "#f87171", "badge": "RUSSIAN AMERICA", "atOffset": 0.35},
                ],
                "callouts": [
                    {"lngLat": [-152.2, 64.2], "text": "1.5 Million km²", "color": "#facc15", "atOffset": 1.2}
                ],
                "sfx": [
                    {"atOffset": 0.08, "type": "whoosh"},
                    {"atOffset": 0.4, "type": "pop"},
                ],
            },
            {
                "id": "scene_2",
                "label": "2. Across the Bering Strait",
                "narration": "Separated from Moscow by thousands of miles, Russian fur traders crossed the Bering Strait into North America.",
                "highlight_phrase": "Bering Strait",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [-152.2, 64.2], "zoom": 3.2, "bearing": -3},
                "cameraEnd": {"center": [-172.0, 64.5], "zoom": 2.7, "bearing": 0},
                "parabolicDip": 0.5,
                "vintage": True,
                "highlights": [
                    {"country": "russia", "style": "solid", "color": "#b91c1c", "glow": "#f87171", "badge": "RUSSIAN EMPIRE", "atOffset": 0.15},
                    {"country": "alaska", "style": "solid", "color": "#dc2626", "glow": "#fbbf24", "badge": "ALASKA", "atOffset": 0.65},
                ],
                "arcs": [
                    {"from": [162.0, 61.5], "to": [-152.2, 64.2], "color": "#fbbf24", "curve": 5.5}
                ],
                "sfx": [
                    {"atOffset": 0.08, "type": "paper"},
                    {"atOffset": 0.65, "type": "whoosh"},
                ],
            },
            {
                "id": "scene_3",
                "label": "3. Crimean War Debt",
                "narration": "Then in 1856, Russia lost the Crimean War, leaving the Tsar's treasury deep in debt.",
                "highlight_phrase": "deep in debt.",
                "pauseAfterSec": 0.0,
                "transitionIn": "title_wipe",
                "titleWipe": "1856",
                "musicMood": "tense",
                "cameraStart": {"center": [35.0, 48.0], "zoom": 2.9, "bearing": 0},
                "cameraEnd": {"center": [42.0, 54.0], "zoom": 2.6, "bearing": 2},
                "parabolicDip": 0.0,
                "vintage": True,
                "highlights": [
                    {"country": "russia", "style": "hatched", "color": "#991b1b", "glow": "#ef4444", "badge": "WAR DEBT", "atOffset": 0.35},
                ],
                "icons": [
                    {"emoji": "💸", "lngLat": [37.6, 55.7], "label": "Treasury Crushed", "atOffset": 1.0}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whip"},
                    {"atOffset": 1.0, "type": "boom"},
                ],
            },
            {
                "id": "scene_4",
                "label": "4. British Threat Next Door",
                "narration": "Worse, Britain controlled neighboring Canada—and Russia knew it could never defend Alaska in another war.",
                "highlight_phrase": "never defend Alaska",
                "pauseAfterSec": 0.0,
                "transitionIn": "whip_pan",
                "musicMood": "tense",
                "cameraStart": {"center": [-135.0, 61.0], "zoom": 2.6, "bearing": 0},
                "cameraEnd": {"center": [-122.0, 59.0], "zoom": 2.9, "bearing": -2},
                "parabolicDip": 0.0,
                "vintage": True,
                "highlights": [
                    {"country": "canada", "style": "solid", "color": "#b45309", "glow": "#f59e0b", "badge": "BRITISH CANADA", "atOffset": 0.15},
                    {"country": "alaska", "style": "hatched", "color": "#dc2626", "glow": "#f87171", "badge": "UNDEFENDED", "atOffset": 0.75},
                ],
                "icons": [
                    {"emoji": "⚠️", "lngLat": [-140.0, 61.5], "label": "Exposed Border", "atOffset": 1.2}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whip"},
                    {"atOffset": 1.2, "type": "buzz"},
                ],
            },
            {
                "id": "scene_5",
                "label": "5. The 1867 Purchase",
                "narration": "So in 1867, Russia sold Alaska to the United States for seven point two million dollars.",
                "highlight_phrase": "seven point two million",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [-122.0, 59.0], "zoom": 2.9, "bearing": -2},
                "cameraEnd": {"center": [-106.0, 46.0], "zoom": 2.4, "bearing": 0},
                "parabolicDip": 0.4,
                "vintage": True,
                "highlights": [
                    {"country": "contiguous_usa", "style": "solid", "color": "#1d4ed8", "glow": "#38bdf8", "badge": "UNITED STATES", "atOffset": 0.25},
                    {"country": "alaska", "style": "solid", "color": "#2563eb", "glow": "#38bdf8", "badge": "PURCHASED 1867", "atOffset": 0.75},
                ],
                "arcs": [
                    {"from": [-150.0, 64.0], "to": [-77.0, 38.9], "color": "#22c55e", "curve": 6.5}
                ],
                "stamp": "SOLD!",
                "sfx": [
                    {"atOffset": 0.35, "type": "whoosh"},
                    {"atOffset": 1.2, "type": "slam"},
                ],
            },
            {
                "id": "scene_6",
                "label": "6. Two Cents Per Acre",
                "narration": "That worked out to roughly two cents an acre—and American newspapers mocked it as Seward's Icebox.",
                "highlight_phrase": "two cents an acre",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [-106.0, 46.0], "zoom": 2.4, "bearing": 0},
                "cameraEnd": {"center": [-151.5, 64.0], "zoom": 3.3, "bearing": 2},
                "parabolicDip": 0.5,
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#2563eb", "glow": "#60a5fa", "badge": "SEWARD'S ICEBOX", "atOffset": 0.25},
                ],
                "counters": [
                    {"label": "Price Per Acre", "from": 100, "to": 2, "suffix": "¢ / acre", "atOffset": 0.45}
                ],
                "sfx": [
                    {"atOffset": 0.45, "type": "tick"},
                    {"atOffset": 1.3, "type": "pop"},
                ],
            },
            {
                "id": "scene_7",
                "label": "7. Klondike Gold & Oil",
                "narration": "Until massive gold strikes in the 1890s and giant Arctic oil fields proved the critics completely wrong.",
                "highlight_phrase": "completely wrong.",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "triumph",
                "cameraStart": {"center": [-151.5, 64.0], "zoom": 3.3, "bearing": 2},
                "cameraEnd": {"center": [-149.5, 65.5], "zoom": 3.5, "bearing": -2},
                "parabolicDip": 0.0,
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#2563eb", "glow": "#fbbf24", "badge": "ALASKA (USA)", "atOffset": 0.1},
                ],
                "icons": [
                    {"emoji": "🪙", "lngLat": [-141.0, 64.2], "label": "Klondike Gold", "atOffset": 0.35},
                    {"emoji": "🛢️", "lngLat": [-148.5, 70.2], "label": "Prudhoe Bay Oil", "atOffset": 1.0},
                ],
                "sfx": [
                    {"atOffset": 0.35, "type": "chime"},
                    {"atOffset": 1.0, "type": "pop"},
                ],
            },
            {
                "id": "scene_8",
                "label": "8. Greatest Bargain Payoff",
                "narration": "Today, Alaska makes up nearly one-fifth of the entire United States—turning a frozen gamble into history's greatest bargain.",
                "highlight_phrase": "history's greatest bargain.",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "triumph",
                "cameraStart": {"center": [-149.5, 65.5], "zoom": 3.5, "bearing": -2},
                "cameraEnd": {"center": [-126.0, 52.0], "zoom": 2.2, "bearing": 0},
                "parabolicDip": 0.0,
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "flag", "flag": "US", "glow": "#fbbf24", "badge": "ALASKA", "atOffset": 0.1},
                    {"country": "contiguous_usa", "style": "solid", "color": "#1d4ed8", "glow": "#38bdf8", "badge": "USA", "atOffset": 0.35},
                ],
                "pill": "$7.2M -> Trillions in Resources",
                "sfx": [
                    {"atOffset": 0.35, "type": "fanfare"},
                    {"atOffset": 1.0, "type": "pop"},
                ],
            },
        ],
    },
}


def _clean_display_text(val: Any) -> str:
    """Safely extracts plain display text (unwrapping dicts/lists) and strips code/markdown syntax."""
    if val is None:
        return ""
    if isinstance(val, dict):
        for k in ("text", "label", "title", "value", "year", "name", "content"):
            if val.get(k) not in (None, ""):
                return _clean_display_text(val[k])
        return ""
    if isinstance(val, (list, tuple)):
        parts = [_clean_display_text(x) for x in val]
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


def _extract_json(raw_text: str) -> Dict[str, Any]:
    """Self-healing JSON parser for LLM responses with stray fences, trailing commas, or unescaped quotes."""
    cleaned = (raw_text or "").strip()
    if "```" in cleaned:
        m = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if m:
            cleaned = m.group(1).strip()
        else:
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    first_brace = cleaned.find("{")
    last_brace = cleaned.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        cleaned = cleaned[first_brace : last_brace + 1]

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    repaired = re.sub(r",\s*([}\]])", r"\1", cleaned)
    repaired = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", repaired)
    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        pass

    try:
        from json_repair import repair_json  # type: ignore

        return json.loads(repair_json(repaired))
    except Exception:
        pass

    candidate = repaired
    for _ in range(16):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            q_idx = candidate.rfind('"', 0, exc.pos)
            if q_idx > 0 and candidate[q_idx - 1] != "\\":
                candidate = candidate[:q_idx] + '\\"' + candidate[q_idx + 1 :]
            else:
                raise
    return json.loads(candidate)


def _sanitize_storyboard(sb: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitizes every visible text field, removes 2D characters, and eliminates scene pauses."""
    for key in ("topic", "youtube_title", "youtube_description"):
        if sb.get(key) is not None:
            sb[key] = _clean_display_text(sb[key])

    for idx, sc in enumerate(sb.get("scenes") or []):
        sc["id"] = str(sc.get("id") or f"scene_{idx + 1}")
        for key in ("label", "narration", "highlight_phrase"):
            if sc.get(key) is not None:
                sc[key] = _clean_display_text(sc[key])
        for key in ("titleWipe", "pill", "stamp", "yearBanner"):
            if sc.get(key) is not None:
                sc[key] = _clean_display_text(sc[key]) or None

        sc["pauseAfterSec"] = 0.0
        sc["characters"] = []

        for hl in sc.get("highlights") or []:
            if hl.get("badge"):
                hl["badge"] = _clean_display_text(hl["badge"])
        for pt in sc.get("paths") or []:
            if pt.get("label"):
                pt["label"] = _clean_display_text(pt["label"])
        for co in sc.get("callouts") or []:
            if co.get("text"):
                co["text"] = _clean_display_text(co["text"])
        for cnt in sc.get("counters") or []:
            if cnt.get("label"):
                cnt["label"] = _clean_display_text(cnt["label"])
        for ic in sc.get("icons") or []:
            if ic.get("label"):
                ic["label"] = _clean_display_text(ic["label"])

    return sb


def discover_gemini_models(api_key: str, preferred: List[str]) -> List[str]:
    skip = ("tts", "image", "embedding", "aqa", "vision", "audio", "robotics")
    discovered: List[str] = []
    clean_key = (api_key or "").strip()
    try:
        r = requests.get(
            f"https://generativelanguage.googleapis.com/v1beta/models?key={clean_key}",
            timeout=15,
        )
        if r.status_code == 200:
            for m in r.json().get("models", []):
                raw_name = (m.get("name") or "").replace("models/", "")
                name = re.sub(r"[^A-Za-z0-9._-]", "", raw_name)
                methods = m.get("supportedGenerationMethods") or []
                if (
                    "gemini" in name
                    and not any(tok in name.lower() for tok in skip)
                    and (not methods or "generateContent" in methods)
                ):
                    discovered.append(name)
    except Exception:
        pass

    clean_pref = [re.sub(r"[^A-Za-z0-9._-]", "", str(p or "").replace("models/", "")) for p in (preferred or [])]
    clean_pref = [p for p in clean_pref if p]
    ordered = [p for p in clean_pref if not discovered or p in discovered]
    for d in discovered:
        if d not in ordered and ("flash" in d or "pro" in d):
            ordered.append(d)
    return ordered or clean_pref or ["gemini-2.5-flash"]


def call_llm_json(
    prompt: str,
    cfg: Dict[str, Any],
    provider: str = "auto",
    log_fn: Optional[Any] = None,
) -> str:
    ai_cfg = cfg.get("ai") or {}
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openrouter_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    if not any([groq_key, gemini_key, openrouter_key, openai_key]):
        raise RuntimeError(
            "No AI API key found in environment (.env). Set GROQ_API_KEY, GEMINI_API_KEY, "
            "OPENROUTER_API_KEY, or OPENAI_API_KEY (or use --demo-offline)."
        )

    order = ai_cfg.get("provider_order", ["groq", "gemini", "openrouter", "openai"]) if provider == "auto" else [provider]
    temp = float(ai_cfg.get("temperature", 0.75))
    timeout_s = int(ai_cfg.get("timeout_sec", 60))
    last_err = "No provider attempted"

    def _openai_compat(url: str, key: str, model: str, label: str) -> str:
        if log_fn:
            log_fn(f"  Calling {label} ({model})...")
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a master geography documentary director and scriptwriter. Output ONLY strict valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": temp,
                "response_format": {"type": "json_object"},
            },
            timeout=(10, timeout_s),
        )
        if resp.status_code != 200:
            raise RuntimeError(f"{label} HTTP {resp.status_code}: {resp.text[:220]}")
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    for prov in order:
        try:
            if prov == "groq" and groq_key:
                return _openai_compat(
                    "https://api.groq.com/openai/v1/chat/completions",
                    groq_key,
                    os.environ.get("GROQ_MODEL", ai_cfg.get("groq_model", "llama-3.3-70b-versatile")),
                    "Groq",
                )
            if prov == "openrouter" and openrouter_key:
                return _openai_compat(
                    "https://openrouter.ai/api/v1/chat/completions",
                    openrouter_key,
                    os.environ.get("OPENROUTER_MODEL", ai_cfg.get("openrouter_model", "google/gemini-2.5-flash")),
                    "OpenRouter",
                )
            if prov == "openai" and openai_key:
                return _openai_compat(
                    "https://api.openai.com/api/v1/chat/completions",
                    openai_key,
                    os.environ.get("OPENAI_MODEL", ai_cfg.get("openai_model", "gpt-4o-mini")),
                    "OpenAI",
                )
            if prov == "gemini" and gemini_key:
                models = discover_gemini_models(gemini_key, ai_cfg.get("gemini_preferred_models") or [])
                for model_name in models:
                    clean_model = re.sub(r"[^A-Za-z0-9._-]", "", str(model_name or "").replace("models/", ""))
                    if not clean_model:
                        clean_model = "gemini-2.5-flash"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent?key={gemini_key}"
                    payload = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": temp},
                    }
                    for attempt in range(1, 4):
                        try:
                            if log_fn:
                                log_fn(f"  Calling Gemini '{clean_model}' (attempt {attempt}/3)...")
                            resp = requests.post(url, json=payload, timeout=(10, timeout_s))
                            if resp.status_code == 200:
                                body = resp.json()
                                candidates = body.get("candidates") or []
                                if not candidates:
                                    last_err = "Empty candidates list from Gemini"
                                    break
                                parts = (candidates[0].get("content") or {}).get("parts") or []
                                if not parts or "text" not in parts[0]:
                                    last_err = "Missing text part in Gemini response"
                                    break
                                return parts[0]["text"]
                            last_err = f"HTTP {resp.status_code}: {resp.text[:180]}"
                            if resp.status_code in (400, 404):
                                break
                            time.sleep(min(10, 3 * attempt))
                        except requests.RequestException as exc:
                            last_err = str(exc)
                            time.sleep(min(10, 3 * attempt))
        except Exception as exc:
            last_err = str(exc)
            if log_fn:
                log_fn(f"  Provider '{prov}' failed: {last_err}")

    raise RuntimeError(f"All AI providers failed: {last_err}")


def generate_blueprint_storyboard(
    topic_spec: Dict[str, Any],
    research: Dict[str, Any],
    cfg: Dict[str, Any],
    preset_name: str = "",
    provider: str = "auto",
    demo_offline: bool = False,
    log_fn: Optional[Any] = None,
) -> Dict[str, Any]:
    """Generates a complete reference-calibrated storyboard JSON from verified research."""
    topic = (topic_spec.get("topic") or "").strip()
    angle = (topic_spec.get("angle") or research.get("angle") or "").strip()
    preset = get_preset(cfg, preset_name)
    active_preset = (preset_name or cfg.get("project", {}).get("style_preset") or "hybrid").lower()

    if demo_offline:
        low = topic.lower()
        key = "alaska" if ("alaska" in low or "russia" in low) else "lesotho"
        if log_fn:
            log_fn(f"Using built-in v3 blueprint offline storyboard: {key}")
        sb = json.loads(json.dumps(OFFLINE_BLUEPRINT_STORYBOARDS[key]))
        sb["preset"] = active_preset
        return _sanitize_storyboard(sb)

    target_dur = int(topic_spec.get("target_duration") or preset.get("target_duration_sec", 60))
    w_min = int(preset.get("target_word_count_min", 150))
    w_max = int(preset.get("target_word_count_max", 210))
    s_min = int(preset.get("scene_count_min", 8))
    s_max = int(preset.get("scene_count_max", 12))

    facts_block = "\n".join(f"- {f}" for f in research.get("verified_facts", []))
    guardrails_block = "\n".join(f"- {u}" for u in research.get("uncertain_notes", []))

    char_rule = "- Do NOT use cartoon characters, faces, or eyes; always keep 'characters' as an empty list []."
    chart_rule = (
        "- You MAY include 1 'chart' (donut, bar, or line) or rolling 'counters' when presenting quantitative comparisons."
        if preset.get("enable_charts")
        else "- Use rolling numeric 'counters' or 'pill' stats instead of full chart overlays."
    )

    prompt = f"""
You are the lead writer and motion-graphics director for a viral geography documentary Shorts channel (fast, continuous, zero boring pauses).
Create a complete {s_min}-{s_max} scene storyboard for:
TOPIC: "{topic}"
ANGLE: "{angle}"
STYLE PRESET: "{active_preset}" ({preset.get("description", "")})

VERIFIED RESEARCH FACTS (use ONLY verified facts; NEVER invent numbers or dates):
{facts_block}

FACT-CHECKING GUARDRAILS:
{guardrails_block}

STORYTELLING & CONTINUOUS-FLOW PACING RULES (CRITICAL):
- Total narration length MUST be {w_min} to {w_max} words (~{target_dur} seconds spoken) with crisp, high-energy sentences (12-20 words per scene).
- Every scene MUST flow seamlessly into the next with zero pause (`pauseAfterSec` MUST be 0.0) and continuous camera motion (zoom delta >= 0.7 or center shift >= 2.5 deg).
- Act 1 (Scenes 1-2, first 8s): Cold-open geographic paradox hook + immediate curiosity question. Zero intros, zero filler, zero subscribe CTAs.
- Act 2-3 (Middle scenes): Escalating visual reveals every 1.2-2.0 seconds (flag fills, glowing arcs, stamps, icons, year banners) with ZERO dead air.
- Act 4-5 (Final scenes): Climax twist + punchy visual payoff answering the opening hook.
- Vary transitions across scenes! Never repeat the same transition consecutively. Allowed `transitionIn`:
  "camera_flight" | "whip_pan" | "title_wipe" | "map_dissolve" | "hard_cut"
- Use semantic color consistency: focal/positive entities in royal blue (#2563eb) or emerald (#16a34a); conflict/opposition/loss in crimson (#dc2626) or amber-orange (#d97706); emphasis callouts in yellow (#facc15).
- STRICT TEXT SAFETY: Never include markdown, backticks, code syntax, brackets, or unescaped double quotes inside any text string. Use single quotes inside narration if quoting a nickname.
- 'pill', 'stamp', 'titleWipe', and 'yearBanner' MUST be short plain strings (e.g., "Two Worlds Apart") or null — NEVER objects or dictionaries. Set "pauseAfterSec" to 0.0.
{char_rule}
{chart_rule}

Return ONLY strict valid JSON matching this schema:
{{
  "topic": "{topic}",
  "preset": "{active_preset}",
  "youtube_title": "Curiosity-driven YouTube Shorts title <= 85 chars with 1 emoji and #Shorts",
  "youtube_description": "2-3 engaging lines summarizing the verified story + #geography #maps #history #shorts",
  "tags": ["geography", "maps", "history", "shorts", "worldfacts"],
  "scenes": [
    {{
      "id": "scene_1",
      "label": "1. Short Beat Label",
      "narration": "1-2 crisp, punchy spoken sentences (12-22 words).",
      "highlight_phrase": "2-3 exact words from narration to highlight yellow",
      "pauseAfterSec": 0.0,
      "transitionIn": "camera_flight",
      "titleWipe": null,
      "musicMood": "curious",
      "cameraStart": {{"center": [lng, lat], "zoom": 3.0, "bearing": 0}},
      "cameraEnd": {{"center": [lng, lat], "zoom": 4.2, "bearing": -3}},
      "parabolicDip": 0.0,
      "vintage": false,
      "highlights": [
        {{
          "country": "Official English country name or sub-region key (e.g., france, alaska, contiguous_usa, lesotho, russia, poland, lithuania)",
          "style": "solid",
          "flag": null,
          "color": "#2563eb",
          "glow": "#38bdf8",
          "badge": "UPPERCASE LABEL",
          "atOffset": 0.15
        }}
      ],
      "paths": [
        {{"points": [[lng1, lat1], [lng2, lat2]], "color": "#38bdf8", "width": 4, "dashed": false, "label": "Optional river/route", "atOffset": 0.4}}
      ],
      "arcs": [
        {{"from": [lng1, lat1], "to": [lng2, lat2], "color": "#fbbf24", "curve": 6.0}}
      ],
      "callouts": [
        {{"lngLat": [lng, lat], "text": "Short Pointer", "color": "#facc15", "atOffset": 0.8}}
      ],
      "counters": [
        {{"label": "Metric Name", "from": 0, "to": 50, "suffix": "%", "atOffset": 0.6}}
      ],
      "icons": [
        {{"emoji": "⛰️", "lngLat": [lng, lat], "label": "Short Label", "atOffset": 0.9}}
      ],
      "characters": [],
      "chart": null,
      "pill": null,
      "stamp": null,
      "yearBanner": null,
      "sfx": [
        {{"atOffset": 0.06, "type": "whoosh"}},
        {{"atOffset": 0.25, "type": "pop"}}
      ]
    }}
  ]
}}

Allowed SFX types: "pop", "whoosh", "whip", "slam", "tick", "chime", "paper", "wind", "boom", "cricket", "buzz", "fanfare".
Allowed musicMood: "curious", "tense", "triumph".
Keep zoom between 1.6 and 6.2. Ensure every scene has at least 1 visual layer (highlight, path, chart, or icon).
"""

    last_parse_err: Optional[Exception] = None
    sb: Optional[Dict[str, Any]] = None
    for attempt in range(1, 4):
        try:
            call_prompt = (
                prompt
                if attempt == 1
                else (
                    prompt
                    + "\n\nCRITICAL: Your previous output had invalid JSON syntax. "
                    "Output ONLY strict valid JSON, escape any quotes properly, and never use markdown fences."
                )
            )
            raw_text = call_llm_json(call_prompt, cfg, provider=provider, log_fn=log_fn)
            sb = _extract_json(raw_text)
            if not sb.get("scenes") or not isinstance(sb["scenes"], list):
                raise ValueError("LLM returned empty or invalid 'scenes' array.")
            break
        except (json.JSONDecodeError, ValueError) as exc:
            last_parse_err = exc
            if log_fn:
                log_fn(f"  Storyboard JSON parse attempt {attempt}/3 failed ({exc}); retrying...")
            time.sleep(1.5)

    if sb is None:
        raise RuntimeError(f"Storyboard JSON parsing failed after 3 attempts: {last_parse_err}")

    sb.setdefault("topic", topic)
    sb["preset"] = active_preset
    return _sanitize_storyboard(sb)