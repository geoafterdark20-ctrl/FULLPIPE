"""
GeoShorts Studio v3 — Autonomous Daily Geography Documentary Production Engine
==============================================================================
Orchestrates the 10-stage reference-calibrated workflow:
  1. Daily Topic Discovery & SQLite History Deduplication (src/topic_discovery.py)
  2. Wikipedia/Wikidata Research & Fact Verification (src/researcher.py)
  3. 5-Act Paradox Hook Script Generation (src/script_storyboard.py)
  4. Blueprint Scene-by-Scene Storyboard Generation (src/script_storyboard.py)
  5. Country, Sub-Region & Universal Flag GeoJSON Resolution (src/geo_resolver.py)
  6-8. Word-Timed TTS + Ducked Music + 12-Cue SFX (-14 LUFS) & True 1080x1920 Render
  9. Automated Quality Control & Self-Repair Loop (src/quality_control.py)
  10. High-CTR Thumbnail, Metadata, Publishing Kit & YouTube Upload (src/youtube_assets.py)
"""

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.audio_engine import build_master_audio_and_timeline
from src.config_loader import get_preset, load_config, setup_logger
from src.geo_resolver import resolve_shapes_for_storyboard
from src.quality_control import auto_repair_storyboard, run_quality_control
from src.researcher import format_sources_markdown, research_topic
from src.script_storyboard import call_llm_json, generate_blueprint_storyboard
from src.topic_discovery import TopicDatabase, discover_daily_topic
from src.video_renderer import render_episode_video
from src.youtube_assets import (
    generate_thumbnail,
    get_youtube_service,
    upload_episode_to_youtube,
    write_publishing_assets,
)

BASE_DIR = Path(__file__).resolve().parent


def slugify(text: str, max_len: int = 48) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return (s[:max_len] or "geoshort").strip("_")


def produce_episode(
    topic_spec: Dict[str, Any],
    cfg: Optional[Dict[str, Any]] = None,
    video_format: str = "",
    preset_name: str = "",
    provider: str = "auto",
    privacy: str = "",
    skip_upload: bool = True,
    demo_offline: bool = False,
    resume_dir: Optional[Path] = None,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """Runs all 10 production stages with checkpointing, QC verification & auto-repair."""
    cfg = cfg or load_config(BASE_DIR)
    logger = setup_logger(BASE_DIR, cfg)
    proj_cfg = cfg.get("project") or {}
    yt_cfg = cfg.get("youtube") or {}
    qc_cfg = cfg.get("quality_control") or {}

    fmt = (video_format or proj_cfg.get("default_format") or "mp4").lower()
    active_preset = (preset_name or proj_cfg.get("style_preset") or "hybrid").lower()
    pub_privacy = privacy or yt_cfg.get("default_privacy", "private")

    episodes_dir = BASE_DIR / proj_cfg.get("episodes_dir", "output/episodes")
    episodes_dir.mkdir(parents=True, exist_ok=True)

    db = TopicDatabase(
        db_path=BASE_DIR / proj_cfg.get("topics_db", "data/topics.db"),
        legacy_used_json=BASE_DIR / "used_topics.json",
    )

    started_at = datetime.now().isoformat()
    raw_topic = (topic_spec.get("topic") or "").strip()
    if not raw_topic:
        llm_fn = None if demo_offline else (lambda p: call_llm_json(p, cfg, provider=provider, log_fn=logger.info))
        discovered = discover_daily_topic(db, cfg, llm_call_fn=llm_fn)
        topic_spec = {**discovered, **topic_spec}
        raw_topic = topic_spec["topic"]
        logger.info(f"Discovered daily topic: '{raw_topic}' (category={topic_spec.get('category')}, score={topic_spec.get('score')})")

    if resume_dir and resume_dir.exists():
        ep_dir = resume_dir
    else:
        ts_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        ep_dir = episodes_dir / f"{ts_id}_{slugify(raw_topic)}"
        ep_dir.mkdir(parents=True, exist_ok=True)

    ckpt_path = ep_dir / "checkpoint.json"
    ckpt: Dict[str, Any] = (
        json.loads(ckpt_path.read_text(encoding="utf-8"))
        if ckpt_path.exists()
        else {"stages": {}, "topic_spec": topic_spec}
    )

    def save_ckpt(stage: str, status: str, detail: Any = None) -> None:
        ckpt["stages"][stage] = {"status": status, "updated_at": datetime.now().isoformat(), "detail": detail}
        ckpt_path.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")

    current_stage = "init"
    try:
        # STEP 2: Research & Fact-Checking
        current_stage = "research"
        res_path = ep_dir / "research_verified.json"
        if ckpt["stages"].get("research", {}).get("status") == "done" and res_path.exists():
            research = json.loads(res_path.read_text(encoding="utf-8"))
        else:
            if progress_cb:
                progress_cb(f"Researching & verifying facts for '{raw_topic}'...")
            logger.info(f"[Step 2] Researching & fact-checking: '{raw_topic}'")
            research = research_topic(topic_spec, offline=demo_offline)
            res_path.write_text(json.dumps(research, indent=2), encoding="utf-8")
            (ep_dir / "sources.md").write_text(format_sources_markdown(research), encoding="utf-8")
            save_ckpt("research", "done", {"sources": len(research.get("sources", []))})

        # STEPS 3 & 4: Script & Blueprint Storyboard
        current_stage = "storyboard"
        sb_raw_path = ep_dir / "storyboard_raw.json"
        if ckpt["stages"].get("storyboard", {}).get("status") == "done" and sb_raw_path.exists():
            storyboard_raw = json.loads(sb_raw_path.read_text(encoding="utf-8"))
        else:
            if progress_cb:
                progress_cb("Generating 5-act script & scene storyboard...")
            logger.info(f"[Steps 3-4] Generating storyboard (preset={active_preset})...")
            storyboard_raw = generate_blueprint_storyboard(
                topic_spec=topic_spec,
                research=research,
                cfg=cfg,
                preset_name=active_preset,
                provider=provider,
                demo_offline=demo_offline,
                log_fn=logger.info,
            )
            sb_raw_path.write_text(json.dumps(storyboard_raw, indent=2), encoding="utf-8")
            script_lines = [
                f"TOPIC: {storyboard_raw['topic']}",
                f"PRESET: {active_preset}",
                f"TITLE: {storyboard_raw.get('youtube_title', '')}",
                "",
                "SCENE-BY-SCENE SCRIPT:",
            ]
            for sc in storyboard_raw.get("scenes", []):
                script_lines.append(f"- [{sc.get('label', '')}] ({sc.get('transitionIn', 'camera_flight')}) {sc.get('narration', '')}")
            (ep_dir / "research_script.txt").write_text("\n".join(script_lines) + "\n", encoding="utf-8")
            save_ckpt("storyboard", "done", {"scenes": len(storyboard_raw.get("scenes", []))})

        # STEP 5: GeoJSON & Flag Resolution
        current_stage = "geo_assets"
        shapes_path = ep_dir / "extra_shapes.json"
        if ckpt["stages"].get("geo_assets", {}).get("status") == "done" and shapes_path.exists():
            extra_shapes = json.loads(shapes_path.read_text(encoding="utf-8"))
        else:
            if progress_cb:
                progress_cb("Resolving GeoJSON country & sub-region polygons...")
            logger.info("[Step 5] Resolving GeoJSON borders & flags...")
            extra_shapes = resolve_shapes_for_storyboard(storyboard_raw, BASE_DIR, cfg, log_fn=logger.info)
            shapes_path.write_text(json.dumps(extra_shapes), encoding="utf-8")
            save_ckpt("geo_assets", "done", {"shapes": len(extra_shapes)})

        # STEP 7: Word-Timed Narration, Music Ducking & 12-Cue SFX (-14 LUFS)
        current_stage = "audio"
        timed_sb_path = ep_dir / "storyboard.json"
        master_audio_path = ep_dir / "narration_master.mp3"
        if (
            ckpt["stages"].get("audio", {}).get("status") == "done"
            and timed_sb_path.exists()
            and master_audio_path.exists()
        ):
            project = json.loads(timed_sb_path.read_text(encoding="utf-8"))
            voice_used = ckpt["stages"]["audio"].get("detail", {}).get("voice", "cached")
        else:
            if progress_cb:
                progress_cb("Generating word-timed narration, ducked music & SFX...")
            logger.info("[Step 7] Building word-timed narration + ducked music + SFX master...")
            with tempfile.TemporaryDirectory() as tmp_dir:
                project, voice_used = build_master_audio_and_timeline(
                    storyboard=storyboard_raw,
                    base_dir=BASE_DIR,
                    work_dir=Path(tmp_dir),
                    out_master_audio=master_audio_path,
                    cfg=cfg,
                    log_fn=logger.info,
                )
            timed_sb_path.write_text(json.dumps(project, indent=2), encoding="utf-8")
            save_ckpt("audio", "done", {"duration": project["duration"], "voice": voice_used})

        # STEPS 6, 8 & 9: Rendering + Automated QC & Self-Repair Loop
        current_stage = "render_and_qc"
        ext = "webm" if fmt == "webm" else "mp4"
        video_path = ep_dir / f"episode.{ext}"
        hero_frame_path = ep_dir / "hero_frame.png"
        qc_path = ep_dir / "qc_report.json"

        max_repairs = int(qc_cfg.get("max_repair_attempts", 2))
        qc_enabled = bool(qc_cfg.get("enabled", True))
        render_info: Dict[str, Any] = {}
        qc_report: Dict[str, Any] = {"passed": True, "issues": [], "metrics": {}}

        for attempt in range(max_repairs + 1):
            if progress_cb:
                progress_cb(f"Rendering 1080x1920 @{cfg['render']['fps']}fps (attempt {attempt + 1})...")
            logger.info(f"[Steps 6 & 8] Rendering video (attempt {attempt + 1}/{max_repairs + 1})...")
            render_info = render_episode_video(
                project=project,
                extra_shapes=extra_shapes,
                master_audio=master_audio_path,
                output_video=video_path,
                base_dir=BASE_DIR,
                cfg=cfg,
                video_format=fmt,
                hero_frame_out=hero_frame_path,
                progress_cb=progress_cb,
                log_fn=logger.info,
            )

            if not qc_enabled:
                break

            logger.info("[Step 9] Running Automated Quality Control...")
            qc_report = run_quality_control(video_path, project, extra_shapes, cfg)
            qc_path.write_text(json.dumps(qc_report, indent=2), encoding="utf-8")

            if qc_report["passed"]:
                logger.info("  QC PASSED: all video, audio, sync & caption checks clean.")
                break

            logger.warning(f"  QC FAILED (attempt {attempt + 1}): {qc_report['issues']}")
            if attempt < max_repairs and auto_repair_storyboard(project, qc_report, cfg):
                timed_sb_path.write_text(json.dumps(project, indent=2), encoding="utf-8")
                logger.info("  Applied automated storyboard repair; re-rendering...")
            else:
                raise RuntimeError(f"Quality Control failed after {attempt + 1} attempt(s): {qc_report['issues']}")

        save_ckpt("render_and_qc", "done", {"render": render_info, "qc_passed": qc_report["passed"]})

        # STEP 10: Thumbnail, Publishing Assets & Optional YouTube Upload
        current_stage = "publishing"
        if progress_cb:
            progress_cb("Generating high-CTR thumbnail & YouTube publishing kit...")
        logger.info("[Step 10] Generating thumbnail & YouTube publishing assets...")
        thumb_path = ep_dir / "thumbnail.png"
        generate_thumbnail(hero_frame_path, thumb_path, storyboard_raw.get("topic", raw_topic))

        youtube_id: Optional[str] = None
        if not skip_upload:
            youtube_id = upload_episode_to_youtube(
                video_path=video_path,
                thumb_path=thumb_path,
                storyboard=storyboard_raw,
                base_dir=BASE_DIR,
                cfg=cfg,
                privacy=pub_privacy,
                log_fn=logger.info,
            )
            save_ckpt("upload", "done", {"youtube_id": youtube_id})

        pub_meta = write_publishing_assets(
            ep_dir=ep_dir,
            storyboard={**storyboard_raw, "duration": project["duration"]},
            research=research,
            qc_report=qc_report,
            video_path=video_path,
            thumb_path=thumb_path,
            youtube_id=youtube_id,
        )

        # Update SQLite history & legacy used_topics.json
        db.mark_topic_produced(storyboard_raw["topic"], category=topic_spec.get("category", "general"))
        db.record_run(
            episode_id=ep_dir.name,
            topic=storyboard_raw["topic"],
            preset=active_preset,
            status="completed",
            duration_sec=project["duration"],
            qc_passed=qc_report["passed"],
            youtube_id=youtube_id,
            output_path=str(video_path),
            started_at=started_at,
        )
        legacy_path = BASE_DIR / "used_topics.json"
        used_list = json.loads(legacy_path.read_text(encoding="utf-8")) if legacy_path.exists() else []
        if storyboard_raw["topic"] not in used_list:
            used_list.append(storyboard_raw["topic"])
            legacy_path.write_text(json.dumps(used_list, indent=2), encoding="utf-8")

        logger.info(f"COMPLETED EPISODE: {video_path} ({project['duration']}s)")
        return {
            "metadata": pub_meta,
            "storyboard": project,
            "extra_shapes": extra_shapes,
            "qc_report": qc_report,
        }

    except Exception as exc:
        logger.error(f"Episode failed at stage '{current_stage}': {exc}")
        save_ckpt(current_stage, "failed", {"error": str(exc)})
        db.log_error(ep_dir.name, raw_topic, current_stage, str(exc))
        db.record_run(
            episode_id=ep_dir.name,
            topic=raw_topic or "unknown",
            preset=active_preset,
            status="failed",
            qc_passed=False,
            started_at=started_at,
        )
        raise


def run_batch(
    topics: List[Any],
    cfg: Dict[str, Any],
    video_format: str = "",
    preset_name: str = "",
    provider: str = "auto",
    skip_upload: bool = True,
    privacy: str = "",
    demo_offline: bool = False,
    resume: bool = False,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    logger = setup_logger(BASE_DIR, cfg)
    episodes_dir = BASE_DIR / cfg.get("project", {}).get("episodes_dir", "output/episodes")
    results: List[Dict[str, Any]] = []
    total = len(topics)
    logger.info(f"Starting sequential batch of {total} topic(s)...")

    for idx, item in enumerate(topics, start=1):
        spec = {"topic": item} if isinstance(item, str) else dict(item)
        t_name = spec.get("topic", f"topic_{idx}")
        logger.info(f"[{idx}/{total}] Processing: '{t_name}'")
        if progress_cb:
            progress_cb(f"[{idx}/{total}] Processing '{t_name}'...")

        resume_dir = None
        if resume and episodes_dir.exists():
            matches = sorted(episodes_dir.glob(f"*_{slugify(t_name)}"), reverse=True)
            if matches:
                meta_f = matches[0] / "youtube_metadata.json"
                if meta_f.exists():
                    existing = json.loads(meta_f.read_text(encoding="utf-8"))
                    if existing.get("qc_passed"):
                        logger.info(f"  Skipping already completed & QC-passed episode: {matches[0].name}")
                        results.append({"topic": t_name, "status": "skipped_completed", "metadata": existing})
                        continue
                resume_dir = matches[0]

        try:
            out = produce_episode(
                topic_spec=spec,
                cfg=cfg,
                video_format=video_format,
                preset_name=preset_name,
                provider=provider,
                privacy=privacy,
                skip_upload=skip_upload,
                demo_offline=demo_offline,
                resume_dir=resume_dir,
                progress_cb=progress_cb,
            )
            results.append({"topic": t_name, "status": "completed", "metadata": out["metadata"], "qc": out["qc_report"]})
        except Exception as err:
            results.append({"topic": t_name, "status": "failed", "error": str(err)})

    summary = {
        "total": total,
        "completed": sum(1 for r in results if r["status"] in ("completed", "skipped_completed")),
        "failed": sum(1 for r in results if r["status"] == "failed"),
        "results": results,
    }
    logger.info(f"Batch complete: {summary['completed']}/{total} succeeded, {summary['failed']} failed.")
    return summary


# ---------------------------------------------------------------------------
# HTTP REST API SERVER (for geoshorts-prototype.html UI & n8n)
# ---------------------------------------------------------------------------
JOBS_LOCK = threading.Lock()
JOBS_STORE: Dict[str, Dict[str, Any]] = {}


def _create_job(kind: str) -> str:
    jid = uuid.uuid4().hex[:10]
    with JOBS_LOCK:
        JOBS_STORE[jid] = {"job_id": jid, "kind": kind, "status": "queued", "message": "Queued", "created_at": datetime.now().isoformat()}
    return jid


def _update_job(jid: str, **kwargs: Any) -> None:
    with JOBS_LOCK:
        if jid in JOBS_STORE:
            JOBS_STORE[jid].update(kwargs)


class ProductionAPIHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:
        if self.path == "/api/health":
            self._send_json(200, {"status": "ok", "version": "3.0"})
            return
        if self.path == "/api/jobs":
            with JOBS_LOCK:
                self._send_json(200, {"jobs": list(JOBS_STORE.values())})
            return
        if self.path.startswith("/api/jobs/"):
            jid = self.path.split("/api/jobs/", 1)[1].strip("/")
            with JOBS_LOCK:
                job = JOBS_STORE.get(jid)
            self._send_json(200 if job else 404, job or {"error": "Job not found"})
            return
        self._send_json(404, {"error": "Endpoint not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        cfg = load_config(BASE_DIR)

        if self.path == "/api/episodes":
            jid = _create_job("episode")

            def _worker() -> None:
                _update_job(jid, status="running", message="Running episode pipeline...")
                try:
                    out = produce_episode(
                        topic_spec=body,
                        cfg=cfg,
                        video_format=body.get("format", ""),
                        preset_name=body.get("preset", ""),
                        provider=body.get("provider", "auto"),
                        skip_upload=body.get("skip_upload", True),
                        demo_offline=bool(body.get("demo_offline", False)),
                        progress_cb=lambda m: _update_job(jid, message=m),
                    )
                    _update_job(
                        jid,
                        status="completed",
                        message="Episode ready!",
                        metadata=out["metadata"],
                        storyboard=out["storyboard"],
                        extra_shapes=out["extra_shapes"],
                    )
                except Exception as exc:
                    _update_job(jid, status="failed", message=str(exc), error=str(exc))

            threading.Thread(target=_worker, daemon=True).start()
            self._send_json(202, {"job_id": jid, "status": "queued"})
            return

        if self.path == "/api/batch":
            topics = body.get("topics") or []
            if not topics:
                self._send_json(400, {"error": "'topics' list is required"})
                return
            jid = _create_job("batch")

            def _batch_worker() -> None:
                _update_job(jid, status="running", message=f"Running batch of {len(topics)} topics...")
                try:
                    summary = run_batch(
                        topics=topics,
                        cfg=cfg,
                        video_format=body.get("format", ""),
                        preset_name=body.get("preset", ""),
                        provider=body.get("provider", "auto"),
                        skip_upload=body.get("skip_upload", True),
                        demo_offline=bool(body.get("demo_offline", False)),
                        resume=bool(body.get("resume", False)),
                        progress_cb=lambda m: _update_job(jid, message=m),
                    )
                    _update_job(jid, status="completed", message="Batch complete!", summary=summary)
                except Exception as exc:
                    _update_job(jid, status="failed", message=str(exc), error=str(exc))

            threading.Thread(target=_batch_worker, daemon=True).start()
            self._send_json(202, {"job_id": jid, "status": "queued"})
            return

        self._send_json(404, {"error": "Endpoint not found"})


def serve_api(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = http.server.ThreadingHTTPServer((host, port), ProductionAPIHandler)
    print(f"GeoShorts Studio v3 Production API listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


def main() -> None:
    cfg = load_config(BASE_DIR)
    parser = argparse.ArgumentParser(description="GeoShorts Studio v3 Daily Documentary Engine")
    sub = parser.add_subparsers(dest="command", required=True)

    # daily (Step 1 -> Step 10 autonomous daily run)
    p_daily = sub.add_parser("daily", help="Auto-discover today's fresh topic and produce a complete episode")
    p_daily.add_argument("--format", choices=["mp4", "webm"], default="")
    p_daily.add_argument("--preset", choices=["hybrid", "cluster_a", "cluster_b"], default="")
    p_daily.add_argument("--provider", choices=["auto", "groq", "gemini", "openrouter", "openai"], default="auto")
    p_daily.add_argument("--privacy", choices=["public", "unlisted", "private"], default="")
    p_daily.add_argument("--skip-upload", action="store_true")
    p_daily.add_argument("--demo-offline", action="store_true")

    # produce (specific topic)
    p_prod = sub.add_parser("produce", help="Produce a complete episode for a specific topic")
    p_prod.add_argument("--topic", type=str, required=True)
    p_prod.add_argument("--angle", type=str, default="")
    p_prod.add_argument("--duration", type=int, default=0)
    p_prod.add_argument("--format", choices=["mp4", "webm"], default="")
    p_prod.add_argument("--preset", choices=["hybrid", "cluster_a", "cluster_b"], default="")
    p_prod.add_argument("--provider", choices=["auto", "groq", "gemini", "openrouter", "openai"], default="auto")
    p_prod.add_argument("--privacy", choices=["public", "unlisted", "private"], default="")
    p_prod.add_argument("--skip-upload", action="store_true")
    p_prod.add_argument("--demo-offline", action="store_true")

    # batch
    p_batch = sub.add_parser("batch", help="Process multiple topics sequentially with checkpointing")
    p_batch.add_argument("--file", type=str, default=None)
    p_batch.add_argument("--topics", nargs="*", default=None)
    p_batch.add_argument("--format", choices=["mp4", "webm"], default="")
    p_batch.add_argument("--preset", choices=["hybrid", "cluster_a", "cluster_b"], default="")
    p_batch.add_argument("--provider", choices=["auto", "groq", "gemini", "openrouter", "openai"], default="auto")
    p_batch.add_argument("--privacy", choices=["public", "unlisted", "private"], default="")
    p_batch.add_argument("--skip-upload", action="store_true")
    p_batch.add_argument("--demo-offline", action="store_true")
    p_batch.add_argument("--resume", action="store_true")

    # test-suite (Phase 6 two-topic end-to-end verification)
    p_test = sub.add_parser("test-suite", help="Run Phase 6 two-topic end-to-end verification & QC comparison")
    p_test.add_argument("--two-topics", action="store_true", default=True)
    p_test.add_argument("--live-ai", action="store_true", help="Use live AI API instead of offline blueprint storyboards")
    p_test.add_argument("--format", choices=["mp4", "webm"], default="mp4")
    p_test.add_argument("--skip-upload", action="store_true", default=True)

    # qc
    p_qc = sub.add_parser("qc", help="Run automated Quality Control on an existing episode directory")
    p_qc.add_argument("--episode-dir", type=str, required=True)

    # topics
    p_top = sub.add_parser("topics", help="Inspect SQLite topic history and production runs")
    p_top.add_argument("--list", action="store_true", default=True)

    # serve
    p_srv = sub.add_parser("serve", help="Start local HTTP Production API")
    p_srv.add_argument("--host", type=str, default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8765)

    # setup-youtube
    sub.add_parser("setup-youtube", help="One-time interactive YouTube OAuth login")

    args = parser.parse_args()

    if args.command == "setup-youtube":
        get_youtube_service(BASE_DIR, cfg)
        print("YouTube OAuth configured successfully.")
        return

    if args.command == "serve":
        serve_api(host=args.host, port=args.port)
        return

    if args.command == "topics":
        db = TopicDatabase(BASE_DIR / cfg["project"]["topics_db"], BASE_DIR / "used_topics.json")
        print("=== TOPIC HISTORY ===")
        for t in db.get_all_topics():
            print(f"  [{t['status'].upper():8s}] ({t['category']}) {t['topic']} (score={t['score']})")
        print("\n=== RECENT PRODUCTION RUNS ===")
        for r in db.get_recent_runs(10):
            print(f"  {r['episode_id']} | status={r['status']} | dur={r['duration_sec']}s | qc={bool(r['qc_passed'])}")
        return

    if args.command == "qc":
        ep_dir = Path(args.episode_dir)
        vid = ep_dir / "episode.mp4" if (ep_dir / "episode.mp4").exists() else ep_dir / "episode.webm"
        sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
        sh = json.loads((ep_dir / "extra_shapes.json").read_text(encoding="utf-8"))
        rep = run_quality_control(vid, sb, sh, cfg)
        (ep_dir / "qc_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return

    if args.command == "daily":
        skip = args.skip_upload or (not bool(cfg.get("youtube", {}).get("auto_upload", False)))
        produce_episode(
            topic_spec={},
            cfg=cfg,
            video_format=args.format,
            preset_name=args.preset,
            provider=args.provider,
            privacy=args.privacy,
            skip_upload=skip,
            demo_offline=args.demo_offline,
        )
        return

    if args.command == "produce":
        produce_episode(
            topic_spec={"topic": args.topic, "angle": args.angle, "target_duration": args.duration},
            cfg=cfg,
            video_format=args.format,
            preset_name=args.preset,
            provider=args.provider,
            privacy=args.privacy,
            skip_upload=args.skip_upload,
            demo_offline=args.demo_offline,
        )
        return

    if args.command == "batch":
        topic_list = json.loads(Path(args.file).read_text(encoding="utf-8")) if args.file else list(args.topics or [])
        if not topic_list:
            raise SystemExit("Provide --file or --topics.")
        run_batch(
            topics=topic_list,
            cfg=cfg,
            video_format=args.format,
            preset_name=args.preset,
            provider=args.provider,
            skip_upload=args.skip_upload,
            privacy=args.privacy,
            demo_offline=args.demo_offline,
            resume=args.resume,
        )
        return

    if args.command == "test-suite":
        demo_topics = [
            {"topic": "Why Lesotho Is Trapped Inside South Africa"},
            {"topic": "Why Russia Sold Alaska To The US"},
        ]
        summary = run_batch(
            topics=demo_topics,
            cfg=cfg,
            video_format=args.format,
            skip_upload=True,
            demo_offline=(not args.live_ai),
        )
        print("\n=== PHASE 6 END-TO-END TEST SUMMARY ===")
        print(json.dumps(summary, indent=2))
        if summary["failed"] > 0:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
