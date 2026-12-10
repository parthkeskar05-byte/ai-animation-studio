#!/usr/bin/env python3
"""
Stage: daemon
24/7 continuous worker loop for the Auto-YouTube media engine.
Optimized for Apple Silicon M3 (8GB RAM):
- PID locking to prevent overlapping renders
- Sequential execution with memory cleanup
- Uses h264_videotoolbox hardware encoding
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pipeline import load_config, latest_job_dir

LOCK_FILE = Path("/tmp/auto_youtube.lock")


def acquire_lock():
    if LOCK_FILE.exists():
        try:
            pid = int(LOCK_FILE.read_text().strip())
            os.kill(pid, 0)  # check if process is alive
            print(f"daemon: already running under PID {pid}. Exiting.")
            return False
        except Exception:
            pass  # stale lock
    LOCK_FILE.write_text(str(os.getpid()))
    return True


def release_lock():
    if LOCK_FILE.exists():
        try:
            LOCK_FILE.unlink()
        except Exception:
            pass


def check_dedup(cfg, topic):
    history_dir = ROOT / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    history_file = history_dir / "produced_topics.json"
    produced = []
    if history_file.exists():
        try:
            produced = json.load(open(history_file, encoding="utf-8"))
        except Exception:
            pass
    if topic in produced:
        return False
    produced.append(topic)
    history_file.write_text(json.dumps(produced, indent=2), encoding="utf-8")
    return True


def run_cycle(cfg_path):
    print(f"\n[{datetime.now(timezone.utc).isoformat()}] daemon: starting new production cycle...")

    # 1. Research / Topic Selection
    res = subprocess.run([sys.executable, str(ROOT / "src" / "research.py"), cfg_path], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"daemon: research failed: {res.stderr}")
        return False

    cfg = load_config(cfg_path)
    job = latest_job_dir(cfg)
    topic_doc = json.load(open(job / "topic.json"))
    topic = topic_doc["topic"]

    if not check_dedup(cfg, topic):
        print(f"daemon: topic '{topic}' already produced; skipping cycle.")
        return True

    print(f"daemon: topic locked -> {topic}")

    # 2. Script
    subprocess.run([sys.executable, str(ROOT / "src" / "script.py"), cfg_path], check=True)

    # 3. Voiceover
    subprocess.run([sys.executable, str(ROOT / "src" / "voiceover.py"), cfg_path], check=True)

    # 4. Scenes (AI visual assets)
    subprocess.run([sys.executable, str(ROOT / "src" / "scenes.py"), cfg_path], check=True)

    # 5. Image-Video Assembly (Long + Shorts)
    subprocess.run([sys.executable, str(ROOT / "src" / "image_video.py"), cfg_path], check=True)

    # 6. Thumbnail
    subprocess.run([sys.executable, str(ROOT / "src" / "thumbnail.py"), cfg_path], check=True)

    # 7. YouTube API Upload (Dual-Format Funnel: Long first, then Shorts linked to Long)
    subprocess.run([sys.executable, str(ROOT / "src" / "upload_youtube_api.py"), cfg_path], check=True)

    print(f"daemon: cycle complete for job {job.name}. Cooling down 60s...")
    time.sleep(60)
    return True


def main():
    ap = argparse.ArgumentParser(description="24/7 Autonomous Media Engine Daemon")
    ap.add_argument("--config", required=True, help="path to config.json")
    args = ap.parse_args()

    if not acquire_lock():
        return 1

    try:
        while True:
            try:
                run_cycle(args.config)
            except Exception as exc:
                print(f"daemon: error in cycle: {exc}", file=sys.stderr)
                time.sleep(120)
    finally:
        release_lock()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
