# DAILY_AUTOMATION_ARCHITECTURE.md
## GeoShorts Studio v3 — Autonomous Daily Video Production System

## 1. End-to-End 10-Stage Daily Pipeline
Every day at the configured schedule (`config.yaml -> scheduler.run_time_24h`), the orchestrator executes:

```text
[Windows Task Scheduler / daily_scheduler.py / n8n]
                       │
                       ▼
  STEP 1: Daily Topic Discovery (src/topic_discovery.py + data/topics.db)
          • Category rotation (borders, enclaves, megaprojects, etymology, economy)
          • AI candidate expansion + curiosity/visual/factual/appeal scoring
          • Fuzzy deduplication against SQLite history (auto-imports used_topics.json)
                       │
                       ▼
  STEP 2: Research & Fact-Checking (src/researcher.py)
          • Queries live Wikipedia REST API + Wikidata/REST Countries
          • Separates verified facts from uncertain claims (never invents stats)
          • Outputs research_verified.json & sources.md
                       │
                       ▼
  STEP 3-4: Blueprint Script & Storyboard (src/script_storyboard.py)
          • Enforces 5-Act Paradox Hook & chosen preset (hybrid / cluster_a / cluster_b)
          • Multi-provider IPv4 fallback: Groq -> Gemini -> OpenRouter -> OpenAI
          • Generates diverse transitions, counters, paths, callouts, charts & SFX cues
                       │
                       ▼
  STEP 5: Visual Asset & GeoJSON Resolution (src/geo_resolver.py)
          • Resolves 180+ country borders (data/world_countries.geojson)
          • Isolates sub-regions/enclaves via data/subregions.json (Alaska, Holland, etc.)
          • Resolves universal ISO2 country flag codes & SVG/PNG textures
                       │
                       ▼
  STEP 7: Word-Timed Narration & Sound Design (src/audio_engine.py)
          • ElevenLabs (/with-timestamps) with automatic Edge-TTS WordBoundary fallback
          • Builds tight 2-4 word reference-style captions synced to real word boundaries
          • Mixes unlimited SFX cues (12 synthesized types, no 24-event cap)
          • Generates/loads mood-matched music beds + FFmpeg sidechain ducking (-19 dB)
          • Two-pass EBU R128 loudness mastering (-14.0 LUFS, -1.0 dBTP true peak)
                       │
                       ▼
  STEP 6 & 8: Deterministic 1080x1920 Rendering (src/video_renderer.py + geoshorts-prototype.html)
          • Serves upgraded Studio v3 HTML5 Canvas engine on localhost
          • Launches Playwright Chromium at true 1080x1920 viewport (headless HUD hidden)
          • Warms up Esri World_Imagery satellite tiles across every keyframe
          • Captures native 1080x1920 PNG frames @ 30fps CFR -> FFmpeg MP4/WebM
          • Saves clean hero frame PNG for thumbnail compositing
                       │
                       ▼
  STEP 9: Automatic Quality Control & Repair Loop (src/quality_control.py)
          • Verifies 1080x1920, 30fps CFR, duration, A/V drift <=0.30s, zero clipping,
            blackdetect, silencedetect, GeoJSON coverage, and caption char bounds
          • On failure: diagnoses root cause -> auto-repairs audio/render -> re-tests
          • Never marks a failed render as completed
                       │
                       ▼
  STEP 10: YouTube Publishing Assets (src/youtube_assets.py)
          • Composites 1080x1920 high-CTR Thumbnail PNG (Pillow)
          • Writes publish_kit.md, youtube_metadata.json, sources.md
          • Optional YouTube Data API v3 upload (+ thumbnail upload)
```

## 2. Preserved Components vs. v3 Upgrades
- **Preserved:** `geoshorts-prototype.html` Canvas 2D Web Mercator core, Esri tile pre-warming, IPv4-forced LLM provider fallback, Edge-TTS/ElevenLabs fallback, checkpointed episode directories, batch `--resume`, and REST API (`serve` on `127.0.0.1:8765`).
- **Fixed Bugs:**
  1. Eliminated the `360x640` Playwright CSS box downscale bug—headless exports now lock `#map-canvas` to exact `1080x1920` CSS & backing-buffer pixels with all UI HUD chrome hidden.
  2. Replaced the 8-flag hardcode with universal flag rendering (built-in vector flags + cached/on-demand ISO2 flags).
  3. Fixed `alaska -> united_states_of_america` polygon bleed using `data/subregions.json` bounding-box extraction.
  4. Removed the 24-SFX hard cap and added real background music + sidechain ducking + `-14 LUFS` mastering.

## 3. Fault Tolerance, Logging & Recovery
- Every stage persists its completion status in `<episode_dir>/checkpoint.json`.
- Every run logs both to stdout and `logs/daily_production.log`.
- SQLite (`data/topics.db`) tracks `topics`, `production_runs`, and `error_logs` so operators can inspect failure history and never re-run a finished topic.
- `daily_scheduler.py` supports both native **Windows Task Scheduler** (`install_daily_task.ps1`) and an always-on Python daemon mode.
