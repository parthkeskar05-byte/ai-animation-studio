#!/usr/bin/env python3
"""
Stage: thumbnail
Build a high-CTR YouTube thumbnail: a graded scene frame from the video,
dark vignette overlay, bold uppercase type, accent bar and channel mark.
Output: 1280x720 JPG.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Pillow is not installed: pip install pillow") from exc

ROOT = Path(__file__).resolve().parents[1]


def latest_job_dir(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    return jobs[-1]


def pick_scene_frame(job: Path):
    scenes = job / "scenes_long"
    if scenes.exists():
        frames = sorted(scenes.glob("scene_*.png"))
        if frames:
            return frames[len(frames) // 3]
    return None


def run(cfg):
    job = latest_job_dir(cfg)
    script_path = job / "script.txt"

    title = cfg["channel"]["name"]
    if script_path.exists():
        title = script_path.read_text(encoding="utf-8").splitlines()[0][:60]

    W, H = 1280, 720
    frame = pick_scene_frame(job)
    if frame and frame.exists():
        base = Image.open(frame).convert("RGB").resize((W, H))
    else:
        base = Image.new("RGB", (W, H), color=(15, 23, 42))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([W * 0.06, H * 0.04, W * 0.94, H * 0.96], fill=(0, 0, 0, 120))
    od.rectangle([0, 0, W, H], fill=(5, 6, 14, 90))
    base = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")

    draw = ImageDraw.Draw(base)
    font_path = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
    try:
        big = ImageFont.truetype(font_path, 92)
        small = ImageFont.truetype(font_path, 40)
    except Exception:
        big = ImageFont.load_default()
        small = ImageFont.load_default()

    hook = title[:44]
    x, y = 60, 260
    for dx, dy in ((5, 5), (3, 3), (-3, -3)):
        draw.text((x + dx, y + dy), hook, font=big, fill=(0, 0, 0))
    draw.text((x, y), hook, font=big, fill=(255, 244, 220))

    draw.rectangle([0, 0, W, 16], fill=(234, 179, 8))
    draw.text((x, y + 120), cfg["channel"]["name"], font=small, fill=(234, 179, 8))
    draw.text((x, y + 170), cfg["channel"].get("niche", ""), font=small, fill=(180, 180, 190))

    out = job / "thumbnail.jpg"
    base.save(out, quality=92)
    print(f"thumbnail: wrote {out} (scene frame + bold type)")
    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)