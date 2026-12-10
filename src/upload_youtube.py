#!/usr/bin/env python3
"""
Stage: uploadYT
Upload long-form video + Shorts to YouTube Studio via Playwright browser automation.

Uses a dedicated persistent Chromium profile (~/.brahma_ai/playwright_profile) so
you stay logged into YouTube — no OAuth client credentials needed. First run
headful for manual login/2FA/consent; cookies persist for later headless runs.

Reads:  output/<job>/video_long.mp4, video_shorts.mp4, thumbnail.jpg, script.txt
Writes: output/<job>/upload_youtube.json  (video ids, urls, status)

Run:  python3 src/upload_youtube.py config/config.json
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

# YouTube Studio selectors — role/aria-first, survive UI redesigns better than IDs
SELECTORS = {
    "create_button": 'button[aria-label="Create"]',
    "upload_direct": 'a[href*="/upload"]',
    "file_input": 'input[type="file"]',
    "title_box": 'ytcp-forms-input-container[id="title-text-box"] input',
    "description_box": 'ytcp-forms-input-container[id="description-text-box"]',
    "thumbnail_input": 'input[type="file"]:nth-of-type(2)',
    "public_radio": 'tp-yt-paper-radio-button[name="PUBLIC"]',
    "private_radio": 'tp-yt-paper-radio-button[name="PRIVATE"]',
    "unlisted_radio": 'tp-yt-paper-radio-button[name="UNLISTED"]',
    "publish_button": 'ytcp-button[id="publish-button"]',
    "done_dialog": 'ytcp-dialog[id="done-dialog"]',
    "video_id_link": 'a[id="video-url"]',
    "save_draft": 'ytcp-button[id="save-draft-button"]',
    "consent_agree": 'text=I agree',
    "consent_continue": 'text=Continue',
}


def latest_job_dir(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    return jobs[-1]


def upload_video(cfg, video_path, thumbnail_path, title, description, privacy="public"):
    """
    Upload a single video to YouTube Studio.

    Returns dict with video_id, url, status, error.
    """
    results = {"video_id": None, "url": None, "status": "failed", "error": None}

    context, playwright = launch_context(cfg)
    page = open_page(context, cfg, "https://studio.youtube.com/")

    try:
        ok, reason = health_check(page, "youtube")
        if not ok:
            results["error"] = reason
            return results

        # Open upload flow — go directly to the upload page where the file input lives.
        page.goto("https://studio.youtube.com/upload")
        human_delay(cfg, 3, 8)

        # Dismiss consent/channel-switch dialogs (best-effort).
        safe_click(page, locator_for(page, SELECTORS["consent_agree"]), timeout=3000)
        human_delay(cfg)
        safe_click(page, locator_for(page, SELECTORS["consent_continue"]), timeout=3000)
        human_delay(cfg)

        # Hidden file input — the stable hook for uploads.
        file_loc = first_locator(page, [SELECTORS["file_input"]], timeout=60000)
        if not file_loc:
            results["error"] = "file input not found"
            return results
        safe_set_input_files(page, file_loc, str(video_path), timeout=60000)

        # Wait for the editor dialog.
        title_loc = first_locator(page, [SELECTORS["title_box"]], timeout=60000)
        if not title_loc:
            results["error"] = "title box not found"
            return results

        # Fill metadata.
        safe_fill(page, title_loc, title)
        human_delay(cfg)

        desc_loc = first_locator(page, [SELECTORS["description_box"]], timeout=5000)
        if desc_loc:
            safe_fill(page, desc_loc, description)
            human_delay(cfg)

        # Thumbnail (optional).
        if thumbnail_path and thumbnail_path.exists():
            thumb_loc = first_locator(page, [SELECTORS["thumbnail_input"]], timeout=10000)
            if thumb_loc:
                safe_set_input_files(page, thumb_loc, str(thumbnail_path), timeout=30000)
                human_delay(cfg)

        # Visibility / privacy.
        privacy_map = {
            "public": SELECTORS["public_radio"],
            "private": SELECTORS["private_radio"],
            "unlisted": SELECTORS["unlisted_radio"],
        }
        priv_loc = first_locator(page, [privacy_map.get(privacy, SELECTORS["public_radio"])], timeout=10000)
        if priv_loc:
            safe_click(page, priv_loc)
            human_delay(cfg)

        # Publish.
        pub_loc = first_locator(page, [SELECTORS["publish_button"]], timeout=30000)
        if pub_loc:
            safe_click(page, pub_loc)
            human_delay(cfg)

            # Wait for the done dialog with the video URL.
            done_loc = first_locator(page, [SELECTORS["done_dialog"]], timeout=60000)
            if done_loc:
                try:
                    vid_link = first_locator(page, [SELECTORS["video_id_link"]], timeout=5000)
                    if vid_link:
                        href = vid_link.get_attribute("href") or ""
                        results["url"] = href
                        if "v=" in href:
                            results["video_id"] = href.split("v=")[-1].split("&")[0]
                        else:
                            results["video_id"] = href.split("/")[-1].split("?")[0]
                except Exception:
                    pass
                results["status"] = "published"
            else:
                # Fallback: save draft rather than blind retry.
                save_loc = first_locator(page, [SELECTORS["save_draft"]], timeout=10000)
                if save_loc:
                    safe_click(page, save_loc)
                results["status"] = "uploaded_publish_unconfirmed"
        else:
            results["error"] = "publish button not found"

    except Exception as exc:  # noqa: BLE001
        results["error"] = str(exc)
    finally:
        close_context(context)

    return results


def run(cfg):
    job = latest_job_dir(cfg)
    long_video = job / "video_long.mp4"
    shorts_video = job / "video_shorts.mp4"
    thumbnail = job / "thumbnail.jpg"
    script_path = job / "script.txt"

    if not long_video.exists() and not shorts_video.exists():
        print(f"uploadYT: no video files in {job}; skipping", file=sys.stderr)
        return False

    title = cfg["channel"]["name"]
    description = cfg["channel"].get("description", "")
    if script_path.exists():
        lines = script_path.read_text(encoding="utf-8").splitlines()
        title = lines[0][:90] if lines else title
        description = "\n".join(lines[1:])[:5000] if len(lines) > 1 else description

    privacy = cfg["channel"].get("defaultPrivacy", "private")

    results = {}
    if long_video.exists():
        results["longForm"] = upload_video(cfg, long_video, thumbnail, title, description, privacy)
        # Human-like pacing between uploads.
        human_delay(cfg, 15, 30)
    if shorts_video.exists():
        short_title = (title + " #Shorts")[:90]
        results["shorts"] = upload_video(
            cfg, shorts_video, thumbnail, short_title, description + "\n\n#Shorts", privacy
        )

    out_path = job / "upload_youtube.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"uploadYT: wrote {out_path}")
    return all(r.get("status") in ("published", "uploaded_publish_unconfirmed") for r in results.values())


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    import json

    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
