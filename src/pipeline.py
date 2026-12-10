#!/usr/bin/env python3
"""
Auto-YouTube pipeline orchestrator.

Stages:
  1. research    - pick a topic (placeholder: feeds into a Claude researcher agent)
  2. script      - write video script (placeholder: feeds into a Claude writer agent)
  3. voiceover   - edge-tts -> mp3
  4. assemble    - ffmpeg: voiceover + background -> long-form (16:9)
  5. shorts      - ffmpeg: long-form -> vertical Shorts/Reels (9:16)
  6. thumbnail   - Pillow -> thumbnail jpg
  7. uploadYT    - Playwright: YouTube Studio upload (long + Shorts)
  8. uploadIG    - Playwright: Instagram Reels upload
  9. schedule    - write next-run marker

Run:  python3 src/pipeline.py --config config/config.json [--stage X]
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

STAGE_ORDER = ["research", "script", "voiceover", "scenes", "image_video", "thumbnail", "uploadYT", "uploadIG", "schedule"]


def load_config(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def latest_job_dir(cfg):
    """Get the most recent job directory."""
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    return jobs[-1]


def ensure_dirs(cfg):
    for key in ["workDir", "backgroundsDir", "musicDir", "logDir"]:
        p = Path(cfg["paths"][key])
        p.mkdir(parents=True, exist_ok=True)
    (ROOT / "logs").mkdir(parents=True, exist_ok=True)


def job_log(cfg, stage, status, detail=""):
    log_dir = Path(cfg["paths"]["logDir"])
    log_dir.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "status": status,
        "detail": detail,
    }
    with open(log_dir / "pipeline.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"[{entry['ts']}] {stage}: {status} {detail}")


def run_stage(name, cfg):
    module_map = {
        "voiceover": "voiceover",
        "higgsfield": "higgsfield_bg",
        "scenes": "scenes",
        "image_video": "image_video",
        "assemble": "assemble",
        "shorts": "shorts",
        "thumbnail": "thumbnail",
        "uploadYT": "upload_youtube_api",
        "uploadIG": "upload_instagram",
    }
    if name == "schedule":
        job_log(cfg, name, "skipped", "delegated to Claude agent / cron")
        return True
    if name == "research":
        import research
        research.run(cfg)
        job_log(cfg, name, "done")
        return True
    if name == "script":
        import script
        script.run(cfg)
        job_log(cfg, name, "done")
        return True
    # Higgsfield stage: skip gracefully if no credits (assemble falls back to colors)
    if name == "higgsfield":
        import higgsfield_bg
        higgsfield_bg.generate_background(cfg, latest_job_dir(cfg))
        job_log(cfg, "higgsfield", "done", "AI bg (or fallback)")
        return True
    if name == "scenes":
        import scenes
        scenes.run(cfg, latest_job_dir(cfg))
        job_log(cfg, "scenes", "done")
        return True
    if name == "image_video":
        import image_video
        image_video.run(cfg, latest_job_dir(cfg))
        job_log(cfg, "image_video", "done")
        return True
    mod = __import__(module_map[name])
    return mod.run(cfg)


def main():
    ap = argparse.ArgumentParser(description="Auto-YouTube pipeline orchestrator")
    ap.add_argument("--config", required=True, help="path to config.json")
    ap.add_argument("--stage", choices=STAGE_ORDER, help="run only this stage")
    ap.add_argument("--from", dest="from_stage", choices=STAGE_ORDER, help="start from this stage")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ensure_dirs(cfg)

    start_idx = STAGE_ORDER.index(args.from_stage) if args.from_stage else 0
    stages = [args.stage] if args.stage else STAGE_ORDER[start_idx:]

    for stage in stages:
        job_log(cfg, stage, "started")
        try:
            ok = run_stage(stage, cfg)
            job_log(cfg, stage, "done" if ok else "failed")
            if not ok:
                print(f"STAGE {stage} FAILED; stopping pipeline.", file=sys.stderr)
                return 1
        except Exception as exc:  # noqa: BLE001
            job_log(cfg, stage, "error", str(exc))
            print(f"STAGE {stage} ERROR: {exc}", file=sys.stderr)
            return 1

    job_log(cfg, "pipeline", "complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
