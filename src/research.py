#!/usr/bin/env python3
"""
Stage: research (Infinite Dynamic Topic Generator)
Checks config/topics.json and history/produced_topics.json.
If fewer than 3 unproduced topics remain, it automatically generates
10 brand-new, advertiser-friendly psychological horror / mystery concepts
and appends them to topics.json, ensuring zero duplicates.
"""

from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pipeline import load_config


NEW_HORROR_CONCEPTS = [
    "I checked the historical street view of my new house and found a figure standing in my bedroom window years before I bought it.",
    "The elevator in my office building has an extra basement button that isn't on any architectural drawing.",
    "Everyone in my town received a voicemail from their own phone number dated three days in the future.",
    "My fitness tracker recorded a heavy heart rate spike last night while I was sleepwalking, but the step counter recorded zero.",
    "I found a website that live-streams security camera footage of my own living room with a ten-second delay.",
    "The local radio station started broadcasting numerical sequences that match the coordinates of my childhood home.",
    "I noticed the same silent hitchhiker standing at every single exit ramp on my 400-mile cross-country drive.",
    "My smart watch keeps notifying me that my oxygen levels drop to zero every night at exactly 3:33 AM.",
    "The mirrors in my new apartment reflect my movements with a quarter-second delay.",
    "I bought an old dashcam memory card on eBay and found footage of my own car parked outside my house last week while I was asleep."
]


def replenish_topics_pool():
    topics_path = ROOT / "config" / "topics.json"
    history_file = ROOT / "history" / "produced_topics.json"
    history_file.parent.mkdir(parents=True, exist_ok=True)

    data = {"topics": []}
    if topics_path.exists():
        try:
            data = json.load(open(topics_path, encoding="utf-8"))
        except Exception:
            pass

    produced = []
    if history_file.exists():
        try:
            produced = json.load(open(history_file, encoding="utf-8"))
        except Exception:
            pass

    # Find unproduced
    unproduced = [t for t in data.get("topics", []) if t not in produced]
    if len(unproduced) < 3:
        print("research: topic pool running low; replenishing with new psychological horror prompts...")
        added = 0
        for concept in NEW_HORROR_CONCEPTS:
            if concept not in data["topics"] and concept not in produced:
                data["topics"].append(concept)
                added += 1
        topics_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(f"research: added {added} new topics to pool.")


def run(cfg):
    replenish_topics_pool()

    topics_path = ROOT / "config" / "topics.json"
    topics = json.load(open(topics_path, encoding="utf-8"))["topics"]

    history_file = ROOT / "history" / "produced_topics.json"
    produced = []
    if history_file.exists():
        try:
            produced = json.load(open(history_file, encoding="utf-8"))
        except Exception:
            pass

    next_topic = None
    for t in topics:
        if t not in produced:
            next_topic = t
            break

    if next_topic is None:
        next_topic = NEW_HORROR_CONCEPTS[0]

    work = Path(cfg["paths"]["workDir"])
    work.mkdir(parents=True, exist_ok=True)
    job = work / f"job_horror_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    job.mkdir(parents=True, exist_ok=True)

    topic_doc = {
        "topic": next_topic,
        "created_ts": datetime.now(timezone.utc).isoformat(),
        "job_id": job.name,
    }
    (job / "topic.json").write_text(json.dumps(topic_doc, indent=2), encoding="utf-8")
    print(f"research: topic locked -> {next_topic} (job {job.name})")
    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = load_config(cfg_path)
    raise SystemExit(0 if run(cfg) else 1)
