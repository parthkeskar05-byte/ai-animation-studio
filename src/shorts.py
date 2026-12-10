#!/usr/bin/env python3
"""
Stage: shorts
Cut the long-form video into vertical 9:16 Shorts/Reels using ffmpeg.
Reads:  output/<job>/video_long.mp4
Writes: output/<job>/video_shorts.mp4
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    job = jobs[-1]
    long_video = job / "video_long.mp4"
    if not long_video.exists():
        print(f"shorts: no video_long.mp4 in {job}; skipping", file=sys.stderr)
        return False

    ffmpeg = cfg["paths"]["ffmpeg"]
    scfg = cfg["video"]["shorts"]
    width, height, fps = scfg["width"], scfg["height"], scfg["fps"]
    max_dur = scfg["maxDurationSec"]

    out_path = job / "video_shorts.mp4"

    # Crop center vertical slice from the 16:9 source, then pad/scale to 9:16,
    # limit to max duration.
    cmd = [
        ffmpeg, "-y",
        "-i", str(long_video),
        "-filter_complex",
        f"[0:v]crop=iw*9/16:ih,scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},trim=duration={max_dur}[v]",
        "-map", "[v]",
        "-map", "0:a?",
        "-c:v", "libopenh264", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    print(f"shorts: wrote {out_path}")
    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
