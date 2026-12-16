# REFERENCE_STYLE_BLUEPRINT.md
## Master Creative & Technical Production Blueprint (Reverse-Engineered from 5 Reference Videos)

This blueprint consolidates verified frame-level observations and measurements from five reference geography documentary Shorts:
1. *Why Cyprus Is Divided — Europe's Strangest Island* (`85.17s`, 30 fps, 190.2 WPM)
2. *Two Countries Once Made HALF the World's GDP* (`137.00s`, 30 fps, 136.6 WPM)
3. *Why USA Built a Giant Wall from Canada to Texas (Great Plains Shelterbelt)* (`94.30s`, 30 fps, 190.9 WPM)
4. *The Difference Between Holland and the Netherlands / Who Are the Dutch?* (`80.73s`, 30 fps, 189.5 WPM)
5. *Why France Is in South America — French Guiana* (`73.17s`, 30 fps, 182.9 WPM)

---

## 1. Common Patterns Across All Five Videos
- **Single-Canvas 2.5D Satellite World:** Every episode anchors viewers on a high-contrast, dark-ocean, natural-earth satellite map. Spatial continuity eliminates viewer disorientation.
- **Zero-Fluff Cold Open:** Narration begins at `0.0–0.3s` with an immediate geographic paradox or counterintuitive fact. Never use channel greetings or generic intros.
- **High Visual-Event Density Without Choppy Cuts:** Hard cuts are rare (only 2–9 per video). Instead, a new visual element (polygon highlight, border draw, counter, arrow, flag, icon, or camera target shift) arrives every `1.2–2.5 seconds`.
- **Semantic Color Coding:** One entity = one consistent color across the video. Royal blue (`#2563EB`), vibrant emerald (`#22C55E`), and warm amber (`#F59E0B`) highlight focal/positive subjects; crimson red (`#DC2626`) and fiery orange (`#EA580C`) signal conflict, opposition, bans, or decline; yellow (`#FACC15`) highlights focal emphasis, circles, and callouts.
- **Micro-Synchronized Audio Design:** Every visual arrival triggers a subtle tailored SFX cue (`pop`, `whoosh`, `whip`, `slam`, `tick`, `chime`, `wind`, `boom`, `cricket`) layered over a minimalist rhythmic underscore ducked cleanly beneath the narrator.
- **No Traditional Subscribe CTAs:** Episodes end cleanly on the narrative payoff (visual bookend matching the opening hook) or a deliberate Part 2 cliffhanger.

---

## 2. Editing Techniques Unique to Individual Reference Videos
- **Video 1 (Cyprus — Geopolitical Division):**
  - Magnifying-glass lens sweep revealing hidden micro-borders (`00:08`).
  - Glowing fracture line splitting a territory during ethnic conflict (`00:41`).
  - Kinetic acronym collapse (`Turkish Republic of Northern Cyprus` -> `TRNC`, `01:08`).
  - Final percentage-breakdown map card summarizing all 4 powers (`01:22`).
- **Video 2 (India & China GDP — Character & Data Documentary / Cluster B):**
  - 3D-extruded landmasses whose vertical elevation scales dynamically with share of GDP.
  - Anthropomorphized country characters (cartoon eyes + gloved arms + speech bubbles).
  - Rapid directional whip-pans with motion blur jumping across continents (`01:12`, `01:22`, `01:36`).
  - Embedded data visualizations: radial donut gauge (`57%`), top stacked comparison bar, balance scale, and dark translucent line chart.
- **Video 3 (US Great Plains Shelterbelt — Environmental Engineering):**
  - 2D scientific cross-section diagram (prairie grass deep roots ripped out by tractor plow, `00:30–00:39`).
  - Volumetric atmospheric wipe (dust storm fills frame to bridge top-down satellite to ground-level `2.5 mi / 4 km` horizon comparison).
  - Animated wind-flow streamlines slowing visibly (`-50%`) as they strike a tree barrier (`01:23`).
- **Video 4 (Holland vs. Netherlands — Etymology & Cartography):**
  - Oversized kinetic 3D text zoom-through (`Netherlands`, `Dutch`, `00:02`, `01:15`).
  - Vintage historical map dissolves highlighting exact etymology (`NEDER` + `LAND` -> `low lands`, `00:18`).
  - Animated letter-deletion morph (`Deutsch` -> strikes `e` and `s` -> `Dutch`, `01:16`).
- **Video 5 (French Guiana — Border Paradox & Colonial History):**
  - Rapid-fire sequential flag-clipped country masks (`00:02–00:09`) followed by a 1.5s silent cricket pause (`00:10`).
  - Heavy rubber-stamp slam with subtle camera shake (`COLONIALISM`, `00:18`).
  - Cultural prop closer over the final modern satellite map (EU passport, Euro coin, baguette).

---

## 3. Exact Pacing Guidelines
| Mode | Target Duration | Spoken Words | Narration Pace | Macro Scenes | Micro Visual Event Interval |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Cluster A (Standard Cartography)** | `75–95 s` | `220–275 w` | `180–195 WPM` | `8–14` | `1.2–2.2 s` |
| **Cluster B (Character & Data)** | `110–135 s` | `270–330 w` | `135–155 WPM` | `10–16` | `1.5–2.5 s` |
| **Hybrid (Default v3 Preset)** | `75–95 s` | `225–285 w` | `175–190 WPM` | `8–14` | `1.2–2.2 s` |

- **Opening 10 Seconds:** Must deliver at least **4 distinct visual state changes** before the explanatory pivot.
- **Pause Control:** Trim normal scene gaps to `0.12–0.18 s` for brisk momentum; insert intentional `0.55–1.0 s` pauses ONLY on comedic punchlines or dramatic turning points (`pauseAfterSec`).

---

## 4. Animation & Transition Rules
- **Continuous Camera Motion:** Never leave the map locked static for >0.8s. Maintain slow push-in, drift, or subtle bearing rotation (`-4°` to `+4°`) during every beat.
- **Easing Standards:**
  - Camera pan/zoom: smooth cubic ease-in-out (`easeInOutCubic`), `0.6–1.2 s`.
  - Badges, icons, pills, flags, characters: overshoot spring (`easeOutBack`), `0.22–0.35 s`.
  - Borders, rivers, arcs: progressive trim-path stroke draw (`0.5–1.5 s`) with outer glow.
  - Numeric counters: ease-out rolling digits (`0.7–1.1 s`).
- **Transition Selection Matrix (Never Repeat One Generic Transition):**
  - *Same region, deeper detail:* Smooth zoom-in (`camera_flight`) or magnifying lens (`lens`).
  - *Neighboring region:* Continuous pan + slight parabolic zoom dip (`parabolicDip: 0.6–1.4`).
  - *Distant continent example:* Directional motion-blur whip-pan (`transitionIn: "whip_pan"`) + `whip` SFX.
  - *Historical flashback:* Sepia parchment overlay blend (`vintage: true`) + serif `yearBanner` + `paper` SFX.
  - *Chapter pivot / contrast:* Kinetic title wipe (`titleWipe`) or heavy stamp slam (`stamp`) + camera shake.
  - *Mechanism / linguistics / scale:* Hard cut or clean panel into 2D diagram (`diagram`).

---

## 5. Typography & Visual Design Rules
- **Basemap:** Deep navy-teal satellite oceans (`#0C2C47`), slightly contrast-boosted natural earth terrain, subtle edge vignette so active overlays command attention.
- **Polygons:** `80–92%` opacity solid, flag-clipped, or diagonal-hatched fill + `3px` crisp white border + soft colored outer glow.
- **3-Tier Typography:**
  1. **Display Callouts / Stats / Years:** Heavy geometric sans (`Inter Black`) or serif (`Georgia Bold` for historical dates), white or highlight yellow (`#FDE047`), strong dark drop shadow.
  2. **Map Labels & Curved Leader Arrows:** Compact uppercase dark pill (`rgba(15,23,42,0.9)`) with colored outline or clean curved white leader arrow pointing to exact coordinates.
  3. **Captions (Lower-Third Safe Zone):** Centered at `Y = 79%` (`1515 px` at 1080×1920), `2–4 words` per chunk, clean white bold sans with dark crisp outline, yellow emphasis on 1 keyword, italic mode for jokes/quotes, max `36 chars` per line to prevent overflow.
- **Vertical Safe Zones (1080×1920):**
  - Top `0–260 px`: Keep clear except top stat pills / progress charts (`Y = 180–340 px`).
  - Center `350–1380 px`: Focal map action, polygons, icons, diagrams.
  - Lower-third `1450–1600 px`: Captions only.
  - Bottom `1620–1920 px` & Right `930–1080 px`: Clear of YouTube Shorts UI buttons.

---

## 6. Audio & Narration Guidelines
- **Master Target:** `-14.0 LUFS` (±0.5 LU), True Peak `<= -1.0 dBTP`, LRA `~11 LU`, 48 kHz Stereo AAC/Opus.
- **Narration:** Clear, studio-crisp conversational documentary narrator (ElevenLabs with automatic Edge-TTS `en-US-AndrewNeural` fallback), word-level timestamp alignment for tight captions.
- **Music Bed & Ducking:** Minimalist rhythmic underscore (`curious`, `tense`, `triumph` moods) automatically sidechain-ducked `-18 to -20 dB` beneath narration, rising gently during deliberate non-speaking beats.
- **12-Cue SFX Palette:** `pop`, `whoosh`, `whip`, `slam`, `tick`, `chime`, `paper`, `wind`, `boom`, `cricket`, `buzz`, `fanfare` (unlimited per video, mixed without dropping cues).

---

## 7. Storytelling Framework (5-Act Retention Loop)
1. **Act 1 — Instant Paradox Hook (0–8 s):** Open immediately with a visual anomaly on the map.
2. **Act 2 — Escalation & Pivot Question (8–14 s):** Deepen the mystery and ask one crisp question (*"So how did this happen?"*).
3. **Act 3 — Geographic / Historical Root Cause (14–40 s):** Rewind chronologically or inspect terrain, rivers, treaties, or borders.
4. **Act 4 — Turning Point & Concrete Proof (40–70 s):** Deliver verifiable statistics, dates, mechanisms, or surprising historical anecdotes (never fabricated).
5. **Act 5 — Crisp Payoff (70–90 s):** Visually reconnect to the opening map state with a clean resolution graphic or cultural punchline.

---

## 8. Scene Construction Rules (v3 Storyboard Contract)
Every scene in `storyboard.json` defines:
- `id`, `label`, `start`, `end`, `narration`, `highlight_phrase`, `pauseAfterSec`
- `cameraStart`, `cameraEnd`, `parabolicDip`, `pitch`
- `transitionIn`: `"camera_flight" | "whip_pan" | "title_wipe" | "map_dissolve" | "hard_cut"`
- `vintage`, `musicMood` (`"curious" | "tense" | "triumph"`)
- Visual layers: `highlights[]` (solid/flag/hatched), `paths[]`, `arcs[]`, `sprites[]`, `icons[]`, `callouts[]`, `counters[]`, `characters[]`, `lens`, `titleWipe`, `chart`, `diagram`, `pill`, `stamp`, `yearBanner`
- Audio & captions: `sfx[]`, `captions[]` (2–4 word word-timed chunks)

---

## 9. Technical Export Specifications
- **Resolution:** `1080 × 1920` (9:16 vertical, native backing buffer capture)
- **Frame Rate:** `30.000 FPS` constant frame rate (CFR)
- **Default Master (MP4):** H.264 (`libx264`), `yuv420p`, CRF 18, `+faststart`; Audio AAC-LC 48 kHz 192 kbps
- **Optional WebM:** VP9 (`libvpx-vp9`), CRF 26, `yuv420p`; Audio Opus 128 kbps

---

## 10. Reusable Editing Style Guide (Operator Checklist)
1. Highlight the exact GeoJSON territory or sub-region on the exact beat the narrator names it.
2. Never place >3 simultaneous callouts on screen—clear or dim previous highlights before introducing new ones.
3. Verify every statistic, year, and border claim against Wikipedia/authoritative sources before script lock.
4. Pair every transition with an intentional camera motivation and matching SFX cue.
5. Never publish an episode that fails automated QC (`resolution`, `fps`, `sync`, `blackdetect`, `clipping`, `captions`).
