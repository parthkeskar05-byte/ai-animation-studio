#!/usr/bin/env python3
"""
Stage: uploadIG
Upload the vertical Shorts video to Instagram Reels via Playwright browser automation.

Uses a dedicated persistent Chromium profile (~/.brahma_ai/playwright_profile) so
you stay logged into Instagram — no Meta app / Graph API OAuth needed. First run
headful for manual login/2FA/consent; cookies persist for later headless runs.

Reads:  output/<job>/video_shorts.mp4, script.txt
Writes: output/<job>/upload_instagram.json  (reel shortcode/url, status)

Run:  python3 src/upload_instagram.py config/config.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from browser_helper import (  # noqa: E402
    launch_context,
    close_context,
    open_page,
    human_delay,
    health_check,
    safe_click,
    safe_fill,
    safe_set_input_files,
    first_locator,
    locator_for,
)

# Instagram Reels selectors — role/aria-first
SELECTORS = {
    "create_button": 'svg[aria-label="New post"], [aria-label="Create new post"]',
    "file_input": 'input[type="file"]',
    "next_button": 'button:has-text("Next"), [role="button"]:has-text("Next")',
    "share_button": 'button:has-text("Share")',
    "caption_box": 'textarea[aria-label="Write a caption..."]',
    "not_now": 'button:has-text("Not now")',
    "only_essential": 'button:has-text("Only allow essential cookies")',
}


def latest_job_dir(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    return jobs[-1]


def upload_reel(cfg, video_path, caption):
    """
    Upload a single Reel to Instagram.

    Returns dict with reel_id, url, status, error.
    """
    result = {"reel_id": None, "url": None, "status": "failed", "error": None}

    context, playwright = launch_context(cfg)
    page = open_page(context, cfg, "https://www.instagram.com/")

    try:
        ok, reason = health_check(page, "instagram")
        if not ok:
            result["error"] = reason
            return result

        # Dismiss consent/notification modals (best-effort).
        safe_click(page, locator_for(page, SELECTORS["only_essential"]), timeout=5000)
        human_delay(cfg)
        safe_click(page, locator_for(page, SELECTORS["not_now"]), timeout=5000)
        human_delay(cfg)

        # Go to Reels upload.
        page.goto("https://www.instagram.com/reels/upload/")
        ok, reason = health_check(page, "instagram")
        if not ok:
            result["error"] = reason
            return result

        page.wait_for_selector(SELECTORS["file_input"], timeout=60000)

        # Upload the video file via hidden input.
        file_loc = first_locator(page, [SELECTORS["file_input"]], timeout=60000)
        if not file_loc:
            result["error"] = "file input not found"
            return result
        safe_set_input_files(page, file_loc, str(video_path), timeout=60000)

        time.sleep(3)  # let the trim editor load

        # Click "Next" through the editor screens (trim, cover/audio), up to 4 times.
        for _ in range(4):
            next_loc = first_locator(page, [SELECTORS["next_button"]], timeout=15000)
            if next_loc:
                safe_click(page, next_loc, timeout=30000)
                human_delay(cfg)
                time.sleep(2)
            else:
                break

        # Fill caption.
        cap_loc = first_locator(page, [SELECTORS["caption_box"]], timeout=30000)
        if cap_loc:
            safe_fill(page, cap_loc, caption)
        human_delay(cfg)
        time.sleep(1)

        # Share.
        share_loc = first_locator(page, [SELECTORS["share_button"]], timeout=60000)
        if share_loc:
            safe_click(page, share_loc, timeout=60000)
            human_delay(cfg)
            time.sleep(5)

            result["url"] = page.url
            if "/reel/" in page.url:
                result["reel_id"] = page.url.split("/reel/")[-1].split("/")[0].split("?")[0]
                result["status"] = "published"
            else:
                result["status"] = "shared_url_unconfirmed"
        else:
            result["error"] = "share button not found"

    except Exception as exc:  # noqa: BLE001
        result["error"] = str(exc)
    finally:
        close_context(context)

    return result


def run(cfg):
    job = latest_job_dir(cfg)
    shorts_video = job / "video_shorts.mp4"
    script_path = job / "script.txt"

    if not shorts_video.exists():
        print(f"uploadIG: no video_shorts.mp4 in {job}; skipping", file=sys.stderr)
        return False

    caption = cfg["channel"]["name"]
    if script_path.exists():
        lines = script_path.read_text(encoding="utf-8").splitlines()
        caption = lines[0][:100] if lines else caption
    caption += cfg.get("instagram", {}).get("captionSuffix", "")

    result = upload_reel(cfg, shorts_video, caption)

    out_path = job / "upload_instagram.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"uploadIG: wrote {out_path} status={result.get('status')}")
    return result.get("status") in ("published", "shared_url_unconfirmed")


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    import json

    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
