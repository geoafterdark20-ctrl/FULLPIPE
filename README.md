# GeoShorts Studio v3 — Daily Automated Geography Documentary System

An end-to-end, reference-calibrated video production engine built on your existing **GeoShorts Studio** HTML5 Canvas compositor (`geoshorts-prototype.html`) and FFmpeg, upgraded to match the editing, pacing, animation, sound design, and storytelling patterns of your five reference videos.

---

## 1. Quick Setup (Windows PowerShell in `E:\fullpipe`)

1. **Extract** `geoshorts_fullpipe_v3.zip` directly into `E:\fullpipe` (keep your existing `.env`, `client_secret.json`, and `youtube_token.json` in place).
2. **Install Python dependencies & Chromium:**
   ```powershell
   cd E:\fullpipe
   py -m pip install -r requirements.txt
   py -m playwright install chromium
   ```
3. **Verify FFmpeg is available on `PATH`:**
   ```powershell
   ffmpeg -version
   ffprobe -version
   ```
4. **Configure API keys (never hardcoded):**
   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```
   Fill in at least one AI key (`GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, or `OPENAI_API_KEY`). ElevenLabs is optional—if omitted or rate-limited, narration automatically falls back to free `Edge-TTS (en-US-AndrewNeural)`.

---

## 2. Run the Phase 6 Two-Topic End-to-End Verification Suite

Render two completely different topics (`Lesotho` + `Alaska`) in true `1080×1920 @ 30fps` MP4 with full sound design, thumbnails, publishing kits, and automated QC verification:

```powershell
# Works offline immediately (zero API keys needed) OR with live AI keys via --live-ai
py geoshorts_autopilot.py test-suite --two-topics --format mp4 --skip-upload
```

Output is saved into organized episode folders under `output\episodes\`:
- `episode.mp4` (1080×1920, 30 fps CFR, H.264/AAC, -14 LUFS)
- `thumbnail.png` (1080×1920 high-CTR YouTube thumbnail)
- `narration_master.mp3` (voice + ducked rhythmic music + 12-cue SFX)
- `storyboard.json` & `storyboard_raw.json`
- `research_verified.json` & `sources.md`
- `qc_report.json` (automated quality control audit)
- `youtube_metadata.json` & `publish_kit.md`
- `checkpoint.json` (stage recovery state)

---

## 3. Daily Autonomous Production

### Run One Fully Autonomous Daily Episode Now (Auto-Discovers Fresh Topic)
```powershell
py geoshorts_autopilot.py daily --skip-upload
```
*(Remove `--skip-upload` once you run `py geoshorts_autopilot.py setup-youtube` and want automatic YouTube Shorts uploads.)*

### Install Permanent Daily Windows Task Scheduler Job
Edit `scheduler.run_time_24h` in `config.yaml` (default `"09:00"`), then run:
```powershell
.\install_daily_task.ps1 -RunTime "09:00"
```
Or run the standalone Python scheduler daemon:
```powershell
py daily_scheduler.py --daemon
```

---

## 4. Other Useful Commands
```powershell
# Produce a specific custom topic with chosen preset (hybrid | cluster_a | cluster_b)
py geoshorts_autopilot.py produce --topic "Why Kaliningrad Belongs To Russia" --preset hybrid --format mp4 --skip-upload

# Re-run automated QC on any rendered episode folder
py geoshorts_autopilot.py qc --episode-dir "output\episodes\<episode_folder>"

# Inspect SQLite topic history & recent production runs
py geoshorts_autopilot.py topics --list

# Start local HTTP Production API (for geoshorts-prototype.html UI & n8n)
py geoshorts_autopilot.py serve --port 8765
```

---

## 5. Customizing Visual Style & Music
- **Style Preset:** Change `project.style_preset` in `config.yaml` between `cluster_a` (pure satellite cartography), `cluster_b` (character-driven data storytelling), and `hybrid` (default).
- **Custom Background Music:** Drop any royalty-free `.mp3` or `.wav` loops named `curious.mp3`, `tense.mp3`, or `triumph.mp3` into `assets\music\`. If absent, v3 synthesizes clean rhythmic documentary beds automatically.
