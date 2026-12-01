"""Configuration and environment loader (zero hardcoded secrets)."""

import logging
import os
import re
from pathlib import Path
from typing import Any, Dict

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

try:
    from dotenv import load_dotenv  # type: ignore
except ImportError:
    load_dotenv = None

DEFAULT_CONFIG: Dict[str, Any] = {
    "project": {
        "name": "GeoShorts Studio v3",
        "style_preset": "hybrid",
        "default_format": "mp4",
        "episodes_dir": "output/episodes",
        "logs_dir": "logs",
        "topics_db": "data/topics.db",
        "world_geojson": "data/world_countries.geojson",
        "subregions_json": "data/subregions.json",
        "html_engine": "geoshorts-prototype.html",
    },
    "style_presets": {
        "cluster_a": {
            "description": "Continuous Satellite Cartography (Ref Videos 1, 3, 4, 5)",
            "target_duration_sec": 82,
            "target_word_count_min": 220,
            "target_word_count_max": 275,
            "scene_count_min": 8,
            "scene_count_max": 14,
            "speaking_rate_wpm": 185,
            "enable_characters": False,
            "enable_charts": False,
        },
        "cluster_b": {
            "description": "Anthropomorphized Data Documentary (Ref Video 2)",
            "target_duration_sec": 122,
            "target_word_count_min": 270,
            "target_word_count_max": 330,
            "scene_count_min": 10,
            "scene_count_max": 16,
            "speaking_rate_wpm": 145,
            "enable_characters": True,
            "enable_charts": True,
        },
        "hybrid": {
            "description": "Cluster A satellite precision + selective charts, counters & comedic beats",
            "target_duration_sec": 85,
            "target_word_count_min": 225,
            "target_word_count_max": 285,
            "scene_count_min": 8,
            "scene_count_max": 14,
            "speaking_rate_wpm": 182,
            "enable_characters": True,
            "enable_charts": True,
        },
    },
    "ai": {
        "provider_order": ["groq", "gemini", "openrouter", "openai"],
        "groq_model": "llama-3.3-70b-versatile",
        "gemini_preferred_models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest"],
        "openrouter_model": "google/gemini-2.5-flash",
        "openai_model": "gpt-4o-mini",
        "temperature": 0.75,
        "timeout_sec": 60,
    },
    "narration": {
        "prefer_elevenlabs": True,
        "elevenlabs_model": "eleven_flash_v2_5",
        "elevenlabs_stability": 0.45,
        "elevenlabs_similarity": 0.78,
        "edge_tts_voice": "en-US-AndrewNeural",
        "edge_tts_rate": "+8%",
        "default_scene_pause_sec": 0.14,
        "dramatic_scene_pause_sec": 0.65,
    },
    "audio": {
        "enable_background_music": True,
        "music_dir": "assets/music",
        "sfx_dir": "assets/sfx",
        "music_volume_under_voice_db": -19.0,
        "sfx_gain_db": -6.0,
        "target_lufs": -14.0,
        "target_true_peak_db": -1.0,
        "target_lra": 11.0,
        "sample_rate": 48000,
    },
    "render": {
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "mp4_crf": 18,
        "mp4_preset": "medium",
        "mp4_audio_bitrate": "192k",
        "webm_crf": 26,
        "tile_warmup_timeout_ms": 10000,
        "basemap": "satellite",
    },
    "quality_control": {
        "enabled": True,
        "max_repair_attempts": 2,
        "min_duration_sec": 22.0,
        "max_duration_sec": 165.0,
        "max_av_sync_drift_sec": 0.30,
        "max_black_frame_sec": 0.50,
        "max_silence_sec": 2.60,
        "max_peak_db": -0.15,
        "min_mean_volume_db": -38.0,
        "max_caption_chars": 36,
    },
    "discovery": {
        "categories": [
            "borders_and_enclaves",
            "geopolitical_divisions",
            "megaprojects_and_nature",
            "etymology_and_maps",
            "economic_history",
            "unusual_territories",
        ],
        "dedup_similarity_threshold": 0.68,
        "verify_with_wikipedia": True,
    },
    "youtube": {
        "auto_upload": False,
        "default_privacy": "private",
        "category_id": "27",
        "client_secret_file": "client_secret.json",
        "token_file": "youtube_token.json",
    },
    "scheduler": {
        "run_time_24h": "09:00",
        "timezone": "local",
        "retry_on_failure": True,
        "max_daily_retries": 2,
        "retry_delay_minutes": 15,
    },
}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _load_dotenv_fallback(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def load_config(base_dir: Path) -> Dict[str, Any]:
    env_path = base_dir / ".env"
    if load_dotenv is not None:
        load_dotenv(dotenv_path=env_path, override=False)
    else:
        _load_dotenv_fallback(env_path)

    cfg_path = base_dir / "config.yaml"
    loaded: Dict[str, Any] = {}
    if cfg_path.exists() and yaml is not None:
        loaded = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}

    cfg = _deep_merge(DEFAULT_CONFIG, loaded)
    cfg["_base_dir"] = str(base_dir)
    return cfg


def get_preset(cfg: Dict[str, Any], preset_name: str = "") -> Dict[str, Any]:
    name = (preset_name or cfg.get("project", {}).get("style_preset") or "hybrid").lower()
    presets = cfg.get("style_presets") or {}
    return presets.get(name) or presets.get("hybrid") or DEFAULT_CONFIG["style_presets"]["hybrid"]


def setup_logger(base_dir: Path, cfg: Dict[str, Any]) -> logging.Logger:
    logs_dir = base_dir / cfg.get("project", {}).get("logs_dir", "logs")
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "daily_production.log"

    logger = logging.getLogger("geoshorts")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    return logger
