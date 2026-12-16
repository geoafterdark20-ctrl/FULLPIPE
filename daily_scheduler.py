"""Phase 4: Autonomous Daily Production Scheduler with Automatic Retry & Error Logging."""

import argparse
import time
from datetime import datetime
from pathlib import Path

from src.config_loader import load_config, setup_logger
from geoshorts_autopilot import BASE_DIR, produce_episode


def run_daily_job_with_retries(skip_upload: bool = False, demo_offline: bool = False) -> bool:
    cfg = load_config(BASE_DIR)
    logger = setup_logger(BASE_DIR, cfg)
    sched_cfg = cfg.get("scheduler") or {}
    yt_cfg = cfg.get("youtube") or {}

    effective_skip_upload = skip_upload or (not bool(yt_cfg.get("auto_upload", False)))
    max_retries = int(sched_cfg.get("max_daily_retries", 2)) if sched_cfg.get("retry_on_failure", True) else 0
    delay_min = int(sched_cfg.get("retry_delay_minutes", 15))

    for attempt in range(max_retries + 1):
        try:
            logger.info(f"=== Daily Scheduled Run (attempt {attempt + 1}/{max_retries + 1}) ===")
            produce_episode(
                topic_spec={},
                cfg=cfg,
                skip_upload=effective_skip_upload,
                demo_offline=demo_offline,
            )
            logger.info("=== Daily Scheduled Run SUCCEEDED ===")
            return True
        except Exception as exc:
            logger.error(f"Daily run attempt {attempt + 1} failed: {exc}")
            if attempt < max_retries:
                logger.info(f"Waiting {delay_min} minute(s) before automatic retry...")
                time.sleep(delay_min * 60)

    logger.error("=== Daily Scheduled Run FAILED after all retries ===")
    return False


def daemon_loop(skip_upload: bool = False, demo_offline: bool = False) -> None:
    cfg = load_config(BASE_DIR)
    logger = setup_logger(BASE_DIR, cfg)
    target_hhmm = str(cfg.get("scheduler", {}).get("run_time_24h", "09:00")).strip()
    last_ran_date = ""

    logger.info(f"GeoShorts Daily Scheduler Daemon active. Configured daily run time: {target_hhmm}")
    while True:
        now = datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        cur_hhmm = now.strftime("%H:%M")
        if cur_hhmm == target_hhmm and last_ran_date != today_str:
            last_ran_date = today_str
            run_daily_job_with_retries(skip_upload=skip_upload, demo_offline=demo_offline)
        time.sleep(20)


def main() -> None:
    parser = argparse.ArgumentParser(description="GeoShorts Studio v3 Daily Scheduler")
    parser.add_argument("--daemon", action="store_true", help="Run continuously and trigger daily at config.yaml time")
    parser.add_argument("--run-now", action="store_true", help="Execute one scheduled daily run immediately")
    parser.add_argument("--skip-upload", action="store_true")
    parser.add_argument("--demo-offline", action="store_true")
    args = parser.parse_args()

    if args.daemon:
        daemon_loop(skip_upload=args.skip_upload, demo_offline=args.demo_offline)
    else:
        ok = run_daily_job_with_retries(skip_upload=args.skip_upload, demo_offline=args.demo_offline)
        if not ok:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
