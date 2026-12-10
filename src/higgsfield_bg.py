#!/usr/bin/env python3
"""
Higgsfield AI video generation for the Auto-YouTube pipeline.

Generates AI video clips using Higgsfield's API (Veo 3.1, Kling, etc.)
as dynamic backgrounds instead of static colors.

Prerequisites:
- Higgsfield CLI installed: /usr/local/bin/higgsfield
- API credentials at ~/.config/higgsfield/
- Credits available on your account

Usage:
    python3 src/higgsfield_bg.py config/config.json
    → writes output/<job>/higgsfield_bg.mp4

If Higgsfield has no credits, this returns False and the pipeline
falls back to color xfade backgrounds.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HIGGSFIELD_BIN = "/usr/local/bin/higgsfield"
DEFAULT_MODEL = "veo3_1_lite"
DEFAULT_PROMPT = "abstract geometric shapes slowly moving in dark blue space, 16:9 cinematic"


def has_credits() -> bool:
    """Check if the Higgsfield account has credits available."""
    try:
        result = subprocess.run(
            [HIGGSFIELD_BIN, "account", "status", "--json"],
            capture_output=True, text=True, timeout=30,
        )
        data = json.loads(result.stdout)
        return data.get("credits", 0) > 0
    except Exception:
        return False


def generate_background(cfg, job_dir) -> bool:
    """
    Generate an AI video background using Higgsfield.

    Returns True on success (file written to job_dir/higgsfield_bg.mp4),
    False on failure (fallback to color xfade backgrounds).
    """
    out_path = job_dir / "higgsfield_bg.mp4"
    if out_path.exists():
        return True  # already generated this run

    if not has_credits():
        print("higgsfield: no credits available, falling back to color backgrounds")
        return False

    hf_model = cfg.get("higgsfield", {}).get("model", DEFAULT_MODEL)
    hf_prompt = cfg.get("higgsfield", {}).get("prompt", DEFAULT_PROMPT)

    try:
        # Create generation job
        result = subprocess.run(
            [HIGGSFIELD_BIN, "generate", "create", hf_model,
             "--prompt", hf_prompt, "--json"],
            capture_output=True, text=True, timeout=60,
        )
        data = json.loads(result.stdout)
        job_id = data.get("job", {}).get("id") or data.get("id")
        if not job_id:
            print(f"higgsfield: no job ID in response: {data}")
            return False

        # Wait for completion
        subprocess.run(
            [HIGGSFIELD_BIN, "generate", "wait", job_id, "--timeout", "300"],
            capture_output=True, text=True, timeout=360,
        )

        # Download the result
        result = subprocess.run(
            [HIGGSFIELD_BIN, "generate", "list", "--json"],
            capture_output=True, text=True, timeout=60,
        )
        jobs_list = json.loads(result.stdout)
        video_url = None
        for j in jobs_list:
            if j.get("id") == job_id and j.get("status") == "completed":
                video_url = j.get("result", {}).get("video_url") or j.get("url")
                break

        if not video_url:
            print("higgsfield: video not found in results")
            return False

        # Download video
        subprocess.run(
            ["curl", "-L", "-o", str(out_path), video_url],
            check=True, capture_output=True, timeout=120,
        )

        print(f"higgsfield: wrote {out_path}")
        return True

    except Exception as exc:
        print(f"higgsfield: error: {exc}")
        return False


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = json.load(open(cfg_path))
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        print("No job directory found")
        sys.exit(1)
    ok = generate_background(cfg, jobs[-1])
    sys.exit(0 if ok else 1)
