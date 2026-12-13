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

OFFLINE_BLUEPRINT_STORYBOARDS: Dict[str, Dict[str, Any]] = {
    "lesotho": {
        "topic": "Why Lesotho Is Trapped Inside South Africa",
        "preset": "hybrid",
        "youtube_title": "Why Is An ENTIRE Country Trapped Inside South Africa? 🤯",
        "youtube_description": (
            "Lesotho is a high-altitude mountain kingdom completely surrounded by South Africa. "
            "Here is the 19th-century history behind one of the world's strangest borders! "
            "#geography #maps #history #lesotho #shorts"
        ),
        "tags": ["geography", "lesotho", "south africa", "maps", "history", "shorts"],
        "scenes": [
            {
                "id": "scene_1",
                "label": "1. Paradox Hook",
                "narration": "Look closely at South Africa. There is an entire country trapped right inside it.",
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
                    {"country": "lesotho", "style": "solid", "color": "#2563eb", "glow": "#38bdf8", "badge": "LESOTHO", "atOffset": 1.1},
                ],
                "callouts": [
                    {"lngLat": [29.2, -28.3], "text": "100% Inside", "color": "#facc15", "atOffset": 1.5}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whoosh"},
                    {"atOffset": 0.2, "type": "pop"},
                ],
            },
            {
                "id": "scene_2",
                "label": "2. Mountain Fortress 1822",
                "narration": "In 1822, King Moshoeshoe united clans high in the Maloti Mountains above one thousand meters.",
                "highlight_phrase": "above one thousand meters.",
                "pauseAfterSec": 0.0,
                "transitionIn": "whip_pan",
                "musicMood": "curious",
                "cameraStart": {"center": [27.0, -29.0], "zoom": 4.5, "bearing": -3},
                "cameraEnd": {"center": [28.3, -29.5], "zoom": 5.6, "bearing": 3},
                "parabolicDip": 0.0,
                "vintage": True,
                "highlights": [
                    {"country": "lesotho", "style": "solid", "color": "#1d4ed8", "glow": "#60a5fa", "badge": "MALOTI REFUGE", "atOffset": 0.2},
                ],
                "yearBanner": "1822",
                "counters": [
                    {"label": "Lowest Elevation", "from": 0, "to": 1400, "suffix": " m", "atOffset": 0.65}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whip"},
                    {"atOffset": 0.65, "type": "tick"},
                ],
            },
            {
                "id": "scene_3",
                "label": "3. British Protection 1868",
                "narration": "Facing Boer invasions, Moshoeshoe secured British protection in 1868, keeping Basutoland out of South Africa's 1910 union.",
                "highlight_phrase": "British protection in 1868",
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
                "id": "scene_4",
                "label": "4. Modern Independence Payoff",
                "narration": "When independence arrived in 1966, Lesotho became one of only three enclaved countries on Earth.",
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
                ],
            },
        ],
    },
    "alaska": {
        "topic": "Why Russia Sold Alaska To The US",
        "preset": "hybrid",
        "youtube_title": "Why Did Russia Sell Alaska For ONLY 2 Cents An Acre? 🤯",
        "youtube_description": (
            "In 1867, the Russian Empire sold 1.5 million square kilometers of Alaska to the United States "
            "for $7.2 million. Here is the story behind history's biggest real-estate deal! "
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
                "cameraStart": {"center": [-158.0, 61.5], "zoom": 3.4, "bearing": -2},
                "cameraEnd": {"center": [-152.2, 62.0], "zoom": 4.0, "bearing": 3},
                "cameraTiltDeg": 24.0,
                "parabolicDip": 0.35,
                "mapStyle": "satellite",
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#dc2626", "glow": "#f87171", "badge": "RUSSIAN AMERICA", "atOffset": 0.25},
                ],
                "pills": [
                    {"lng": -152.2, "lat": 64.2, "text": "1.5 Million km²"}
                ],
                "weatherFX": {"type": "snow", "intensity": 0.45},
                "sfx": [
                    {"atOffset": 0.08, "type": "whoosh"},
                    {"atOffset": 0.35, "type": "pop"},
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
                "cameraStart": {"center": [-152.2, 62.0], "zoom": 4.0, "bearing": 3},
                "cameraEnd": {"center": [-172.0, 62.0], "zoom": 3.5, "bearing": -3},
                "cameraTiltDeg": 20.0,
                "parabolicDip": 0.55,
                "mapStyle": "satellite",
                "vintage": False,
                "highlights": [
                    {"country": "russia", "style": "solid", "color": "#b91c1c", "glow": "#f87171", "badge": "RUSSIAN EMPIRE", "atOffset": 0.15},
                    {"country": "alaska", "style": "solid", "color": "#dc2626", "glow": "#fbbf24", "badge": "ALASKA", "atOffset": 0.45},
                ],
                "arcs": [
                    {"from": [162.0, 61.5], "to": [-152.2, 64.2], "color": "#fbbf24", "width": 4.0, "dashed": True}
                ],
                "sfx": [
                    {"atOffset": 0.08, "type": "whoosh"},
                    {"atOffset": 0.45, "type": "pop"},
                ],
            },
            {
                "id": "scene_3",
                "label": "3. Crimean War Debt 1856",
                "narration": "Then in 1856, Russia lost the Crimean War, leaving the Tsar's treasury deep in debt.",
                "highlight_phrase": "deep in debt.",
                "pauseAfterSec": 0.0,
                "transitionIn": "whip_pan",
                "musicMood": "tense",
                "cameraStart": {"center": [35.0, 48.0], "zoom": 3.6, "bearing": -4},
                "cameraEnd": {"center": [37.6, 55.7], "zoom": 4.4, "bearing": 3},
                "cameraTiltDeg": 28.0,
                "parabolicDip": 0.65,
                "mapStyle": "parchment",
                "vintage": True,
                "highlights": [
                    {"country": "russia", "style": "solid", "color": "#b91c1c", "glow": "#f87171", "badge": "RUSSIAN EMPIRE", "atOffset": 0.2},
                ],
                "dynamicTexts": [
                    {"lng": 37.6, "lat": 58.0, "text": "1856", "style": "era_serif"}
                ],
                "pills": [
                    {"lng": 35.0, "lat": 47.0, "text": "Crimean War Debt"}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whip"},
                    {"atOffset": 0.55, "type": "boom"},
                ],
            },
            {
                "id": "scene_4",
                "label": "4. British Threat From Canada",
                "narration": "Bankrupt and isolated, Russia feared rival Britain would simply seize undefended Alaska from neighboring Canada.",
                "highlight_phrase": "seize undefended Alaska",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "tense",
                "cameraStart": {"center": [-138.0, 60.0], "zoom": 3.4, "bearing": 2},
                "cameraEnd": {"center": [-134.0, 59.0], "zoom": 3.5, "bearing": -2},
                "cameraTiltDeg": 22.0,
                "parabolicDip": 0.50,
                "mapStyle": "parchment",
                "vintage": True,
                "highlights": [
                    {"country": "canada", "style": "solid", "color": "#b45309", "glow": "#f59e0b", "badge": "BRITISH CANADA", "atOffset": 0.15},
                    {"country": "alaska", "style": "hatched", "color": "#dc2626", "glow": "#f87171", "badge": "UNDEFENDED", "atOffset": 0.45},
                ],
                "arcs": [
                    {"from": [-124.0, 59.5], "to": [-147.0, 63.0], "color": "#f59e0b", "width": 3.8, "dashed": True}
                ],
                "sfx": [
                    {"atOffset": 0.05, "type": "whoosh"},
                    {"atOffset": 0.6, "type": "slam"},
                ],
            },
            {
                "id": "scene_5",
                "label": "5. Two Cents Per Acre 1867",
                "narration": "So in 1867, Moscow sold Alaska to the United States for seven point two million dollars, just two cents an acre.",
                "highlight_phrase": "two cents an acre.",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "curious",
                "cameraStart": {"center": [-124.0, 58.5], "zoom": 4.1, "bearing": -3},
                "cameraEnd": {"center": [-151.0, 62.0], "zoom": 3.8, "bearing": 4},
                "cameraTiltDeg": 26.0,
                "parabolicDip": 0.45,
                "mapStyle": "parchment",
                "vintage": True,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#2563eb", "glow": "#38bdf8", "badge": "PURCHASED 1867", "atOffset": 0.25},
                ],
                "priceTags": [
                    {"lng": -155.0, "lat": 63.8, "text": "$7.2M", "subtext": "2¢ / acre", "color": "#ef4444"}
                ],
                "flagSwaps": [
                    {"lng": -145.5, "lat": 62.2, "fromCode": "RU", "toCode": "US", "swapAt": 0.5, "scale": 1.15}
                ],
                "sfx": [
                    {"atOffset": 0.35, "type": "tick"},
                    {"atOffset": 0.85, "type": "slam"},
                ],
            },
            {
                "id": "scene_6",
                "label": "6. Seward's Folly",
                "narration": "American critics mocked the deal as Seward's Icebox, calling it a frozen wasteland.",
                "highlight_phrase": "Seward's Icebox",
                "pauseAfterSec": 0.0,
                "transitionIn": "whip_pan",
                "musicMood": "curious",
                "cameraStart": {"center": [-151.0, 62.0], "zoom": 3.8, "bearing": 4},
                "cameraEnd": {"center": [-149.5, 62.0], "zoom": 4.6, "bearing": -2},
                "cameraTiltDeg": 28.0,
                "parabolicDip": 0.25,
                "mapStyle": "parchment",
                "vintage": True,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#60a5fa", "glow": "#93c5fd", "badge": "ALASKA", "atOffset": 0.2},
                ],
                "angledStamps": [
                    {"lng": -149.5, "lat": 63.5, "text": "SEWARD'S FOLLY", "bg": "#facc15", "fg": "#0b0d10", "rotationDeg": -8}
                ],
                "weatherFX": {"type": "snow", "intensity": 0.5},
                "sfx": [
                    {"atOffset": 0.08, "type": "whip"},
                    {"atOffset": 0.55, "type": "slam"},
                ],
            },
            {
                "id": "scene_7",
                "label": "7. Gold & Oil Twist",
                "narration": "Then prospectors struck massive gold and Arctic oil, turning a seven million dollar gamble into trillions.",
                "highlight_phrase": "gold and Arctic oil",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "triumph",
                "cameraStart": {"center": [-149.5, 62.0], "zoom": 4.6, "bearing": -2},
                "cameraEnd": {"center": [-145.0, 62.0], "zoom": 5.2, "bearing": 3},
                "cameraTiltDeg": 30.0,
                "parabolicDip": 0.30,
                "mapStyle": "satellite",
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "solid", "color": "#2563eb", "glow": "#fbbf24", "badge": "ALASKA", "atOffset": 0.2},
                ],
                "dynamicTexts": [
                    {"lng": -145.0, "lat": 64.5, "text": "GOLD & OIL", "style": "highlighter_wipe", "rotationDeg": -6}
                ],
                "odometerCards": [
                    {"label": "Resource Value", "from": 7, "to": 1000, "prefix": "$", "suffix": "B+", "lon": -148.0, "lat": 61.5}
                ],
                "sfx": [
                    {"atOffset": 0.2, "type": "chime"},
                    {"atOffset": 0.7, "type": "fanfare"},
                ],
            },
            {
                "id": "scene_8",
                "label": "8. Greatest Bargain Payoff",
                "narration": "Today, Alaska stands as America's Arctic powerhouse and history's greatest bargain.",
                "highlight_phrase": "history's greatest bargain.",
                "pauseAfterSec": 0.0,
                "transitionIn": "camera_flight",
                "musicMood": "triumph",
                "cameraStart": {"center": [-145.0, 62.0], "zoom": 5.2, "bearing": 3},
                "cameraEnd": {"center": [-124.0, 50.0], "zoom": 3.4, "bearing": 0},
                "cameraTiltDeg": 22.0,
                "parabolicDip": 0.45,
                "mapStyle": "satellite",
                "vintage": False,
                "highlights": [
                    {"country": "alaska", "style": "flag", "flag": "US", "glow": "#fbbf24", "badge": "ALASKA (USA)", "atOffset": 0.1},
                    {"country": "contiguous_usa", "style": "solid", "color": "#1d4ed8", "glow": "#38bdf8", "badge": "USA", "atOffset": 0.35},
                ],
                "pills": [
                    {"lng": -132.0, "lat": 54.0, "text": "$7.2M → Trillions in Resources"}
                ],
                "sfx": [
                    {"atOffset": 0.3, "type": "fanfare"},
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
    s = s.replace("->", "→")
    s = re.sub(r"[\{\}\[\]]", "", s)
    return " ".join(s.split()).strip()


def _clean_title_no_hashtags(title: str) -> str:
    """Removes #Shorts or any #hashtags from the YouTube title to prevent CTR drop."""
    no_tags = re.sub(r"(?:^|\s)#\w+", "", title or "")
    return " ".join(no_tags.split()).strip()[:75]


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


_WIDGET_PRIORITY = [
    "countryPopouts",
    "borderTraces",
    "blockedArrows",
    "corridorRibbons",
    "elevationBars",
    "zoomLoupes",
    "characterProps",
    "leaderCallouts",
    "movingUnits",
    "mapClusters",
    "speechBubbles",
    "odometerCards",
    "priceTags",
    "flagSwaps",
    "flowTransfers",
    "burstPuffs",
    "spinClocks",
    "spotlightRings",
    "measureLines",
    "routeTrackers",
    "dynamicTexts",
    "sketchAnnotates",
    "angledStamps",
    "statusBadges",
]

_PER_VIDEO_CAPS = {
    "characterProps": 3,
    "speechBubbles": 2,
    "dynamicTexts": 3,
    "odometerCards": 1,
    "flowTransfers": 2,
    "burstPuffs": 1,
    "priceTags": 2,
    "angledStamps": 2,
    "flagSwaps": 2,
    "spinClocks": 2,
}

_HERO_REPEAT_KEYS = ("characterProps", "odometerCards", "burstPuffs", "spotlightRings", "priceTags")


def _infer_archetype(sb: Dict[str, Any]) -> str:
    if sb.get("archetype"):
        return str(sb["archetype"])
    items = sb.get("beats") or sb.get("scenes") or []
    blob = f"{sb.get('topic', sb.get('title', ''))} " + " ".join(
        b.get("narration", "") or b.get("text", "") or " ".join(w.get("word", "") for w in b.get("captions", []))
        for b in items
    )
    bl = blob.lower()
    if any(k in bl for k in ("bought", "purchase", "sold", "million", "price", "treaty")):
        return "territorial_deal"
    if any(k in bl for k in ("time zone", "utc", "clock", "meridian", "sunrise")):
        return "time_scale"
    if any(k in bl for k in ("gdp", "economy", "wealth", "trade", "oil", "export")):
        return "economy_boom"
    if any(k in bl for k in ("bridge", "rail", "canal", "tunnel", "highway", "route")):
        return "infrastructure"
    if any(k in bl for k in ("ice", "snow", "glacier", "desert", "climate", "warming")):
        return "climate_nature"
    return "border_anomaly"


def _beat_spoken_text(beat: Dict[str, Any]) -> str:
    txt = str(beat.get("narration") or beat.get("text") or "").strip()
    if txt:
        return txt
    caps = beat.get("captions") or []
    return " ".join(str(w.get("word") or w.get("text") or "") for w in caps).strip()


def _hero_signature(items: List[Dict[str, Any]]) -> str:
    parts = []
    for it in items:
        lng = round(float(it.get("lng", it.get("lon", 0.0))), 1)
        lat = round(float(it.get("lat", 0.0)), 1)
        subj = str(it.get("text") or it.get("label") or "").strip().lower()
        parts.append(f"{lng},{lat}:{subj}")
    return "|".join(parts)


_COMEDIC_CHAR_TYPES = ("shrug", "facepalm", "sweat_drop", "side_eye", "ruler_fail")
_ALLOWED_MICRO_SFX = ("pop", "whoosh", "stamp_thud", "cash_ding", "record_scratch")
_SERIOUS_TOPIC_RE = re.compile(
    r"\b(genocide|massacre|atrocity|atrocities|famine|holocaust|casualties|bombing|refugee|humanitarian crisis|active war)\b",
    re.IGNORECASE,
)


def enforce_visual_budget(storyboard: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic anti-clutter governor enforcing literal triggers, anti-repetition, and density caps."""
    beats = storyboard.get("beats") or storyboard.get("scenes") or []
    if not beats:
        return storyboard

    global_strict = bool(storyboard.get("strict_manual", False))
    topic_blob = f"{storyboard.get('topic', storyboard.get('title', ''))} " + " ".join(
        _beat_spoken_text(b) for b in beats
    )
    is_serious_topic = bool(_SERIOUS_TOPIC_RE.search(topic_blob))
    pruned = 0

    for b_idx, beat in enumerate(beats):
        if global_strict or beat.get("strict_manual"):
            continue
        spoken = _beat_spoken_text(beat).lower()

        if beat.get("priceTags") and not re.search(
            r"(\$|¢|\b(dollar|cost|price|million|billion|acre|cent|paid|bought|sold|deal|purchase|fee|debt)\b)",
            spoken,
        ):
            pruned += len(beat["priceTags"])
            beat["priceTags"] = []

        is_elevation_stat = bool(
            re.search(
                r"\b(elevation|altitude|lowest point|highest point|above sea level|meters? high|m high|feet tall|ft tall|peak)\b",
                spoken,
            )
        )
        has_horiz_distance = bool(
            re.search(
                r"\b(mile|miles|mi|km|kilometer|kilometers|kilometre|kilometres|league|leagues|wide|long|across|apart|stretch|distance)\b",
                spoken,
            )
        )
        if beat.get("measureLines") and (is_elevation_stat or not has_horiz_distance):
            if is_elevation_stat and not beat.get("odometerCards") and not beat.get("labels"):
                ml0 = beat["measureLines"][0]
                lbl_txt = str(ml0.get("text") or ml0.get("label") or "").strip()
                if lbl_txt and ml0.get("from"):
                    beat.setdefault("labels", []).append(
                        {"style": "data_pill", "text": lbl_txt, "lon": ml0["from"][0], "lat": ml0["from"][1]}
                    )
            pruned += len(beat["measureLines"])
            beat["measureLines"] = []

        if beat.get("characterProps"):
            kept_chars = []
            for cp in beat["characterProps"]:
                ctype = cp.get("type", "walker")
                if ctype == "walker" and re.search(r"\b(cross|walk|border|foot|step|travel|path|move)\b", spoken):
                    kept_chars.append(cp)
                elif ctype == "clock_check" and re.search(r"\b(watch|clock|hour|hours|time|ahead|behind|forward)\b", spoken):
                    kept_chars.append(cp)
                elif ctype == "wake_sun" and re.search(r"\b(wake|sun|sunrise|rise|morning|ten am|10 am|10:00|day|sleep)\b", spoken):
                    kept_chars.append(cp)
                elif ctype == "crowd" and re.search(r"\b(people|resident|residents|citizen|citizens|population|crowd|town|clan|clans|family|live|islanders|prospectors|miners|seekers|thousands|millions|settlers|workers|soldiers|troops|rush)\b", spoken):
                    kept_chars.append(cp)
                elif ctype == "decision_stamp" and re.search(r"\b(king|queen|ruler|law|decree|shift|shifted|merge|control|refused|empire|politics|politicians|power)\b", spoken):
                    kept_chars.append(cp)
                elif ctype in _COMEDIC_CHAR_TYPES and not is_serious_topic:
                    kept_chars.append(cp)
                else:
                    pruned += 1
            beat["characterProps"] = kept_chars

        if is_serious_topic and beat.get("speechBubbles"):
            pruned += len(beat["speechBubbles"])
            beat["speechBubbles"] = []
        if is_serious_topic and beat.get("freezeGag"):
            pruned += 1
            beat["freezeGag"] = None

        if beat.get("sfxEvents"):
            clean_sfx = []
            for ev in beat["sfxEvents"][:3]:
                if isinstance(ev, dict) and ev.get("type") in _ALLOWED_MICRO_SFX:
                    clean_sfx.append({
                        "type": ev["type"],
                        "atProgress": max(0.0, min(0.98, float(ev.get("atProgress", 0.2)))),
                    })
            beat["sfxEvents"] = clean_sfx

        if beat.get("weatherFX") and not beat.get("_explicit_weather_fx") and not re.search(
            r"\b(snow|ice|cold|winter|freeze|frost|wind|sand|dust|desert|storm|rain|climate|green|bloom|spring|warm|arctic|glacier|alaska|siberia|polar)\b",
            spoken,
        ):
            pruned += 1
            beat["weatherFX"] = None

        has_historical = bool(
            re.search(r"\b(1\d{3}|[1-9]\d{2})\b", spoken)
            or re.search(
                r"\b(century|historical|ancient|empire|treaty|colonial|war|era|kingdom|nineteenth|eighteenth|seventeenth)\b",
                spoken,
            )
        )
        if not has_historical:
            prev_parchment = b_idx > 0 and beats[b_idx - 1].get("mapStyle") == "parchment"
            if beat.get("mapStyle") == "parchment" and not beat.get("_explicit_map_style") and not prev_parchment:
                beat["mapStyle"] = "satellite"
                pruned += 1
            dts = beat.get("dynamicTexts") or []
            kept_dts = [dt for dt in dts if dt.get("style") != "era_serif"]
            pruned += len(dts) - len(kept_dts)
            beat["dynamicTexts"] = kept_dts

    for i in range(1, len(beats)):
        prev_b = beats[i - 1]
        cur_b = beats[i]
        for hk in _HERO_REPEAT_KEYS:
            if prev_b.get(hk) and cur_b.get(hk):
                if _hero_signature(prev_b[hk]) == _hero_signature(cur_b[hk]):
                    pruned += len(cur_b[hk])
                    cur_b[hk] = []

    video_counts: Dict[str, int] = {k: 0 for k in _PER_VIDEO_CAPS}
    weather_scenes = 0
    for beat in beats:
        for key, cap in _PER_VIDEO_CAPS.items():
            items = beat.get(key) or []
            if not items:
                continue
            rem = max(0, cap - video_counts[key])
            if len(items) > rem:
                pruned += len(items) - rem
                beat[key] = items[:rem]
            video_counts[key] += len(beat[key])

        if beat.get("weatherFX"):
            if weather_scenes >= 2:
                beat["weatherFX"] = None
                pruned += 1
            else:
                weather_scenes += 1

    for i in range(1, len(beats)):
        prev_z = float((beats[i - 1].get("cameraEnd") or {}).get("zoom", 3.5))
        cur_cam_end = beats[i].get("cameraEnd") or {}
        cur_z = float(cur_cam_end.get("zoom", 3.5))
        if prev_z < 6.5 and cur_z < 6.5 and abs(cur_z - prev_z) < 0.35:
            delta = 0.85 if i % 2 == 1 else -0.55
            cur_cam_end["zoom"] = round(max(2.05, cur_z + delta), 3)

    # Comedic visual governor: max 2 comedic moments (speechBubbles or comedic characterProps) per video, never consecutive
    comedic_count = 0
    prev_had_comedy = False
    for beat in beats:
        if global_strict or beat.get("strict_manual"):
            continue
        has_sb = bool(beat.get("speechBubbles"))
        has_freeze = bool(beat.get("freezeGag"))
        has_comedic_char = any(
            cp.get("type") in _COMEDIC_CHAR_TYPES for cp in (beat.get("characterProps") or [])
        )
        if not (has_sb or has_comedic_char or has_freeze):
            prev_had_comedy = False
            continue
        if prev_had_comedy or comedic_count >= 2:
            saved_bubble = beat["speechBubbles"][0] if has_sb else None
            if has_sb:
                pruned += len(beat["speechBubbles"])
                beat["speechBubbles"] = []
            if has_freeze:
                pruned += 1
                beat["freezeGag"] = None
            if has_comedic_char:
                kept = [cp for cp in beat["characterProps"] if cp.get("type") not in _COMEDIC_CHAR_TYPES]
                pruned += len(beat["characterProps"]) - len(kept)
                beat["characterProps"] = kept
            # Never leave a beat with zero visual overlays after comedic pruning
            has_any_overlay = any(bool(beat.get(k)) for k in _WIDGET_PRIORITY)
            if not has_any_overlay:
                if saved_bubble and saved_bubble.get("text"):
                    beat.setdefault("leaderCallouts", []).append({
                        "lng": saved_bubble.get("lng", saved_bubble.get("lon", 0)),
                        "lat": saved_bubble.get("lat", 0),
                        "text": saved_bubble["text"],
                        "triggerWord": saved_bubble.get("triggerWord"),
                        "delay": saved_bubble.get("delay", 0.25),
                    })
                else:
                    hl0 = (beat.get("highlights") or [{}])[0]
                    fallback_txt = str(hl0.get("badge") or beat.get("label") or "").strip()
                    if fallback_txt:
                        cam = beat.get("cameraEnd") or beat.get("cameraStart") or {}
                        center = cam.get("center") or [0, 0]
                        beat.setdefault("pills", []).append({
                            "lng": center[0],
                            "lat": center[1],
                            "text": fallback_txt,
                            "delay": 0.25,
                        })
            prev_had_comedy = False
        else:
            comedic_count += 1
            prev_had_comedy = True

    for beat in beats:
        active_layers = [k for k in _WIDGET_PRIORITY if beat.get(k)]
        # Allow up to 3 staggered on-map layers when triggerWord/delay timestamps are spaced apart
        if len(active_layers) > 3:
            for drop_k in active_layers[3:]:
                pruned += len(beat[drop_k])
                beat[drop_k] = []

    storyboard["archetype"] = _infer_archetype(storyboard)
    return storyboard


def _sanitize_storyboard(sb: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitizes every visible text field, strips title hashtags, eliminates scene pauses, and enforces visual budget."""
    for key in ("topic", "youtube_title", "youtube_description"):
        if sb.get(key) is not None:
            sb[key] = _clean_display_text(sb[key])

    if sb.get("youtube_title"):
        sb["youtube_title"] = _clean_title_no_hashtags(sb["youtube_title"])

    sb.setdefault("style_preset", "hybrid_signature")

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
        if "cameraTiltDeg" in sc and sc["cameraTiltDeg"] is not None:
            sc["cameraTiltDeg"] = max(0.0, min(55.0, float(sc["cameraTiltDeg"])))
        for pk in ("pitchStart", "pitchEnd"):
            if sc.get(pk) is not None:
                sc[pk] = max(0.0, min(55.0, float(sc[pk])))
        for bk in ("bearingStart", "bearingEnd"):
            if sc.get(bk) is not None:
                sc[bk] = max(-35.0, min(35.0, float(sc[bk])))
        if sc.get("mapStyle") not in ("satellite", "parchment"):
            sc["mapStyle"] = "parchment" if sc.get("vintage") else "satellite"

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
        for dt in sc.get("dynamicTexts") or []:
            if dt.get("text"):
                dt["text"] = _clean_display_text(dt["text"])
        for cp in sc.get("characterProps") or []:
            if cp.get("label"):
                cp["label"] = _clean_display_text(cp["label"])
        for sb_b in sc.get("speechBubbles") or []:
            if sb_b.get("text"):
                sb_b["text"] = _clean_display_text(sb_b["text"])[:28]
        for on_map_k in ("countryPopouts", "borderTraces", "zoomLoupes", "leaderCallouts", "movingUnits"):
            for item in sc.get(on_map_k) or []:
                for tk in ("label", "text", "triggerWord"):
                    if item.get(tk):
                        item[tk] = _clean_display_text(item[tk])
        for mc in sc.get("mapClusters") or []:
            for it in mc.get("items") or [mc]:
                for tk in ("label", "triggerWord"):
                    if it.get(tk):
                        it[tk] = _clean_display_text(it[tk])
        for fx_key in ("snapZoom", "cameraShake", "freezeGag"):
            if sc.get(fx_key) is not None and not isinstance(sc[fx_key], dict):
                sc[fx_key] = {"atProgress": 0.35} if sc[fx_key] else None
        for pt in sc.get("priceTags") or []:
            if pt.get("text"):
                pt["text"] = _clean_display_text(pt["text"])
        for st in sc.get("angledStamps") or []:
            if st.get("text"):
                st["text"] = _clean_display_text(st["text"])
        for sb_item in sc.get("statusBadges") or []:
            if sb_item.get("text"):
                sb_item["text"] = _clean_display_text(sb_item["text"])
        for lbl in sc.get("labels") or []:
            if lbl.get("text"):
                lbl["text"] = _clean_display_text(lbl["text"])

    return enforce_visual_budget(sb)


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
    """Generates a tight 25-35s reference-calibrated storyboard JSON from verified research."""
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

    target_dur = int(topic_spec.get("target_duration") or preset.get("target_duration_sec", 30))
    w_min = int(preset.get("target_word_count_min", 65))
    w_max = int(preset.get("target_word_count_max", 85))
    s_min = max(7, int(preset.get("scene_count_min", 8)))
    s_max = max(10, int(preset.get("scene_count_max", 10)))

    facts_block = "\n".join(f"- {f}" for f in research.get("verified_facts", []))
    guardrails_block = "\n".join(f"- {u}" for u in research.get("uncertain_notes", []))

    char_rule = "- Do NOT use cartoon characters, faces, or eyes; always keep 'characters' as an empty list []."
    chart_rule = (
        "- Include 1 rolling numeric 'counters' or 'pill' comparison when presenting scale or quantitative contrast."
        if preset.get("enable_charts")
        else "- Use rolling numeric 'counters' or 'pill' stats instead of full chart overlays."
    )

    prompt = f"""
You are the lead writer and motion-graphics director for a high-retention geography Shorts channel (ultra-tight 25-35s pacing, zero filler, 45%+ completion rate).
Create a complete {s_min}-{s_max} scene storyboard for:
TOPIC: "{topic}"
ANGLE: "{angle}"
STYLE PRESET: "{active_preset}" ({preset.get("description", "")})

VERIFIED RESEARCH FACTS (use ONLY verified facts; NEVER invent numbers or dates):
{facts_block}

FACT-CHECKING GUARDRAILS:
{guardrails_block}

STRICT RETENTION & PACING RULES (CRITICAL):
- Total narration word count across ALL scenes combined MUST be strictly {w_min} to {w_max} words (~{target_dur} seconds spoken). Do NOT exceed {w_max} words!
- Write {s_min}-{s_max} ultra-punchy beats (4.5-7.5s each, 10-16 words per beat). NEVER produce 4 marathon scenes. Every single beat must deliver a visual map reveal or surprising fact.
- Every beat MUST flow seamlessly into the next with zero pause (`pauseAfterSec` MUST be 0.0), active camera motion (minimum +-0.5 zoom delta or >= 2.5 deg pan), and parabolic swoop fly-throughs (`parabolicDip`: 0.25-0.65) when flying between regions.
- Beat 1 (First 4-5s): Cold-open visual paradox or scale shock hook. Zero greetings, zero intros, zero subscribe CTAs.
- Middle Beats: Escalating visual proof (zero beats > 6s as bare empty map! Historical years MUST trigger `era_serif` `dynamicTexts`, deals MUST trigger `priceTags`/`flagSwaps`/`flowTransfers`, climax twists MUST trigger `highlighter_wipe` `dynamicTexts`/`odometerCards`/`characterProps`).
- Final Beat: Sharp climax twist + visual payoff answering the opening hook immediately.
- Vary transitions across scenes! Never repeat the same transition consecutively. Allowed `transitionIn`:
  "camera_flight" | "whip_pan" | "title_wipe" | "map_dissolve" | "hard_cut"
- Use semantic color consistency: focal/positive entities in royal blue (#2563eb) or emerald (#16a34a); conflict/opposition/loss in crimson (#dc2626) or amber-orange (#d97706); emphasis callouts in yellow (#facc15).
- STRICT TEXT SAFETY: Never include markdown, backticks, code syntax, brackets, or unescaped double quotes inside any text string. Use single quotes inside narration if quoting a nickname.
- 'pill', 'stamp', 'titleWipe', and 'yearBanner' MUST be short plain strings (e.g., "4x Larger Than India") or null — NEVER objects or dictionaries. Set "pauseAfterSec" to 0.0.
- HYBRID SIGNATURE VISUALS (CRITICAL — SELECTIVE & ANTI-CLUTTER):
  * Vary camera framing & 3D choreography EVERY beat (Wide Hook -> Tight Border Zoom -> 45-55° 3D Mountain/Coast Flyover -> Parchment Historical Tilt -> Corridor Sweep -> Wide Pull-Back). Use `"pitchStart"`/`"pitchEnd"` (`0` to `55`), `"bearingStart"`/`"bearingEnd"` (`-35` to `+35`), and `"parabolicDip"` (`0.0` to `0.85` for long-distance swoops).
  * 0.15s BEAT ENTRY RULE: Always ensure the first visual element of EVERY beat triggers at `<= 0.25s` (no dead-air map holds), followed by staggered `triggerWord` reveals at `~1.8s` and `~3.2s`.
  * Use `"mapStyle"`: `"satellite"` (default) or `"parchment"` (ONLY on historical beats with a year/era).
  * Use `"dynamicTexts"` (`"style"`: `"era_serif"` | `"punch_text"` | `"highlighter_wipe"`) ONLY on 2-3 major turning-point scenes (never every scene).
  * Activate Core 6 2D elements (`"priceTags"`, `"flagSwaps"`, `"sketchAnnotates"`, `"odometerCards"`, `"flowTransfers"`, `"weatherFX"`, `"spinClocks"`, `"measureLines"`, `"routeTrackers"`, `"spotlightRings"`, `"angledStamps"`, `"statusBadges"`, `"burstPuffs"`) ONLY when literally earned by the spoken words of that scene (max 1-2 per scene, include at least 1 breathing scene with only camera motion + country highlight).
  * CONTINUOUS ON-MAP STORYTELLING (CRITICAL — ZERO BARE DRIFTING MAP):
    - Every 4-6s beat MUST specify 2-3 word-synced `triggerWord` on-map motion graphics firing every 1.5-2.5s so visuals continuously evolve with the voiceover:
      1. `countryPopouts`: `[{{"country": "france", "scale": 1.10, "liftY": -22, "targetLngLat": [lng, lat] | null, "label": "...", "triggerWord": "keyword"}}]` (lifted 3D pop-out or size-comparison overlay).
      2. `borderTraces`: `[{{"points": [[lng1, lat1], ...], "color": "#FACC15", "from": 0, "to": 730, "suffix": " km", "triggerWord": "keyword"}}]` (laser border trace with live ticking distance).
      3. `zoomLoupes`: `[{{"lng": lng, "lat": lat, "zoomFactor": 2.6, "label": "...", "triggerWord": "keyword"}}]` (260px circular magnifying inset with tangent lines — ONLY anchor on borders, coastlines, bridges, or tiny enclaves, never empty interior land).
      4. `leaderCallouts`: `[{{"lng": lng, "lat": lat, "text": "...", "icon": "📍", "triggerWord": "keyword"}}]` (animated pulse dot + 2-segment elbow leader line + dark glass card).
      5. `movingUnits`: `[{{"unit": "ship"|"plane"|"truck"|"rocket"|"coin", "from": [lng1, lat1], "to": [lng2, lat2], "label": "...", "triggerWord": "keyword"}}]` (animated unit along curved route).
      6. `mapClusters`: `[{{"items": [{{"type": "gold"|"oil"|"fort"|"launchpad"|"radar"|"city"|"warning"|"crown"|"flag", "lng": lng, "lat": lat, "label": "...", "triggerWord": "keyword"}}]}}]` (sequential radar-ripple icon bursts).
      7. `blockedArrows`: `[{{"from": [lng1, lat1], "to": [lng2, lat2], "color": "#EF4444", "triggerWord": "keyword"}}]` (arrows slamming into crimson barrier bars for enclaves/blockades).
      8. `corridorRibbons`: `[{{"from": [lng1, lat1], "to": [lng2, lat2], "originLabel": "...", "destLabel": "...", "triggerWord": "keyword"}}]` (glowing route ribbon + origin/destination pins).
      9. `elevationBars`: `[{{"lng": lng, "lat": lat, "from": 0, "to": 3482, "unit": "m", "label": "...", "triggerWord": "keyword"}}]` (vertical 3D altitude gauge).
  * DEADPAN WIT & SIGHT GAGS: On light/quirky geography topics (borders, enclaves, time zones, territorial deals, weird maps), weave 1-2 brief, dry, deadpan punchlines into narration (NO cringe memes, NO slang) and optionally add `"speechBubbles"` (`[{{"lng": ..., "lat": ..., "text": "Short quip <= 28 chars", "tailDir": "down"}}]`) or comedic `"characterProps"` (`"shrug"`, `"facepalm"`, `"sweat_drop"`, `"side_eye"`, `"ruler_fail"`). Max 2 comedic moments per video, NEVER on consecutive beats, and strictly FORBIDDEN on tragic/sensitive topics.
  * Keep everything on the 2.5D satellite/parchment map (NO full-screen text slides). Pair key reveals with `sfxEvents` (`"pop"` | `"whoosh"` | `"stamp_thud"` | `"cash_ding"`).
{char_rule}
{chart_rule}

HIGH-CTR YOUTUBE TITLE RULES (CRITICAL):
- `youtube_title` MUST be under 60 characters, framed as a punchy question (`?`) OR bold myth-busting claim.
- Capitalize ONLY ONE high-contrast emphasis word in ALL CAPS (e.g., TWO, ONE, NEVER, ZERO, ENTIRE, ACTUALLY).
- NEVER put `#Shorts` or any `#hashtags` in `youtube_title` (put `#shorts #geography #maps #history` ONLY in `youtube_description`).

Return ONLY strict valid JSON matching this schema:
{{
  "topic": "{topic}",
  "preset": "{active_preset}",
  "youtube_title": "Punchy question or bold claim <= 60 chars with ONE ALL-CAPS word and NO hashtags",
  "youtube_description": "2 short lines summarizing the verified story + #shorts #geography #maps #history",
  "tags": ["geography", "maps", "history", "shorts", "worldfacts"],
  "scenes": [
    {{
      "id": "scene_1",
      "label": "1. Short Beat Label",
      "narration": "1-2 crisp, punchy spoken sentences (13-19 words).",
      "highlight_phrase": "2-3 exact words from narration to highlight yellow",
      "pauseAfterSec": 0.0,
      "transitionIn": "camera_flight",
      "titleWipe": null,
      "musicMood": "curious",
      "cameraStart": {{"center": [lng, lat], "zoom": 3.0, "bearing": 0}},
      "cameraEnd": {{"center": [lng, lat], "zoom": 4.2, "bearing": -3}},
      "cameraTiltDeg": 32.0,
      "parabolicDip": 0.0,
      "mapStyle": "satellite",
      "countryPopouts": [],
      "borderTraces": [],
      "zoomLoupes": [],
      "leaderCallouts": [],
      "movingUnits": [],
      "mapClusters": [],
      "snapZoom": null,
      "cameraShake": null,
      "freezeGag": null,
      "sfxEvents": [],
      "vintage": false,
      "dynamicTexts": [],
      "characterProps": [],
      "speechBubbles": [],
      "odometerCards": [],
      "priceTags": [],
      "flagSwaps": [],
      "flowTransfers": [],
      "spinClocks": [],
      "sketchAnnotates": [],
      "angledStamps": [],
      "spotlightRings": [],
      "measureLines": [],
      "pills": [],
      "weatherFX": null,
      "highlights": [
        {{
          "country": "Official English country name or sub-region key (e.g., france, alaska, contiguous_usa, india, russia, china)",
          "style": "solid",
          "flag": null,
          "color": "#2563eb",
          "glow": "#38bdf8",
          "badge": "UPPERCASE LABEL",
          "atOffset": 0.15
        }}
      ],
      "paths": [
        {{"points": [[lng1, lat1], [lng2, lat2]], "color": "#38bdf8", "width": 4, "dashed": false, "label": "Optional route", "atOffset": 0.4}}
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
        {{"emoji": "🌍", "lngLat": [lng, lat], "label": "Short Label", "atOffset": 0.9}}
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
Keep zoom between 1.6 and 6.2. Ensure every scene has at least 1 visual layer (highlight, path, counter, or icon).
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
