#!/usr/bin/env python3
"""
Stage: voiceover
Generate MP3 voiceover from a script using edge-tts.
Reads:  output/<job>/script.txt
Writes: output/<job>/voiceover.mp3
"""

import asyncio
import json
import os
import sys
from pathlib import Path

try:
    import edge_tts  # type: ignore
except ImportError as exc:  # pragma: no cover - guidance only
    raise SystemExit("edge-tts is not installed: pip install edge-tts") from exc

ROOT = Path(__file__).resolve().parents[1]


def latest_job_dir(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir. Run research/script stage first.")
    return jobs[-1]


async def generate(script_path, out_path, cfg):
    tts = cfg.get("tts", {})
    communicate = edge_tts.Communicate(
        script_path.read_text(encoding="utf-8"),
        voice=tts.get("voice", "en-US-GuyMultilingualNeural"),
        rate=tts.get("rate", "+10%"),
        volume=tts.get("volume", "+0%"),
        pitch=tts.get("pitch", "+0Hz"),
    )
    await communicate.save(str(out_path))


def run(cfg):
    job = latest_job_dir(cfg)
    script_path = job / "script.txt"
    if not script_path.exists():
        print(f"voiceover: no script.txt in {job}; skipping", file=sys.stderr)
        return False
    out_path = job / "voiceover.mp3"
    asyncio.run(generate(script_path, out_path, cfg))
    print(f"voiceover: wrote {out_path} ({out_path.stat().st_size} bytes)")
    return True


if __name__ == "__main__":
    import json
    cfg = json.load(open(sys.argv[1]) if len(sys.argv) > 1 else open(ROOT / "config" / "config.json"))
    raise SystemExit(0 if run(cfg) else 1)
