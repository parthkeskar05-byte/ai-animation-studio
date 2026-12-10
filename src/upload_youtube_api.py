#!/usr/bin/env python3
"""
YouTube Data API v3 upload module — official replacement for browser automation.

No bot detection, no OAuth app review needed for personal use, 100 uploads/day quota.

Setup (one-time):
  1. Create a Google Cloud project at https://console.cloud.google.com/
  2. Enable the YouTube Data API v3
  3. Create OAuth 2.0 credentials (Desktop app type)
  4. Download the client secrets JSON, save as config/youtube_client_secrets.json
  5. Run the script once — it will open a browser for you to authorize
  6. Tokens are saved to config/youtube_token.json and reused automatically

Usage:
  python3 src/upload_youtube_api.py config/config.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

try:
    from google.auth.transport.requests import Request  # type: ignore
    from google.oauth2.credentials import Credentials  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from googleapiclient.discovery import build  # type: ignore
    from googleapiclient.http import MediaFileUpload  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Google API libraries not installed: "
        "pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client"
    ) from exc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"


def get_authenticated_service(cfg: dict):
    """Build an authenticated YouTube API service object.

    Handles OAuth2 flow on first run; reuses saved tokens thereafter.
    """
    b = cfg.get("youtube", {})
    client_secrets_file = b.get(
        "client_secrets_file",
        str(ROOT / "config" / "youtube_client_secrets.json"),
    )
    token_file = b.get("token_file", str(ROOT / "config" / "youtube_token.json"))

    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(client_secrets_file):
                raise SystemExit(
                    f"YouTube client secrets not found: {client_secrets_file}\n"
                    "Download OAuth client secrets from Google Cloud Console "
                    "and save to config/youtube_client_secrets.json"
                )
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets_file, SCOPES)
            creds = flow.run_local_server(port=0)
        # Save credentials for next run
        with open(token_file, "w", encoding="utf-8") as f:
            f.write(creds.to_json())

    return build(API_SERVICE_NAME, API_VERSION, credentials=creds)


def latest_job_dir(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    return jobs[-1]


def upload_video(youtube, cfg, video_path, thumbnail_path, title, description, privacy="private"):
    """Upload a single video via YouTube Data API v3.

    Returns dict with video_id, url, status, error.
    """
    results = {"video_id": None, "url": None, "status": "failed", "error": None}

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "categoryId": str(cfg["channel"].get("categoryId", "22")),
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)

    try:
        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"  Upload progress: {int(status.progress() * 100)}%")

        results["video_id"] = response["id"]
        results["url"] = f"https://www.youtube.com/watch?v={response['id']}"
        results["status"] = "published"

        # Set thumbnail if provided
        if thumbnail_path and thumbnail_path.exists():
            try:
                youtube.thumbnails().set(
                    videoId=response["id"],
                    media_body=MediaFileUpload(str(thumbnail_path)),
                ).execute()
            except Exception as thumb_exc:  # noqa: BLE001
                print(f"  Thumbnail upload failed (non-fatal): {thumb_exc}")

    except Exception as exc:  # noqa: BLE001
        results["error"] = str(exc)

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
        title = lines[0][:100] if lines else title
        description = "\n".join(lines[1:])[:5000] if len(lines) > 1 else description

    privacy = cfg["channel"].get("defaultPrivacy", "private")

    youtube = get_authenticated_service(cfg)

    results = {}
    long_video_id = None
    if long_video.exists():
        print("Uploading long-form video via YouTube Data API...")
        results["longForm"] = upload_video(
            youtube, cfg, long_video, thumbnail, title, description, privacy
        )
        long_video_id = results["longForm"].get("video_id")
        print(f"  Long-form: {results['longForm'].get('status')} - {results['longForm'].get('url', '')}")

    if shorts_video.exists():
        short_title = (title + " #Shorts")[:100]
        short_desc = description
        if long_video_id:
            short_desc += f"\n\nWatch the full breakdown: https://www.youtube.com/watch?v={long_video_id}"
        print("Uploading Shorts via YouTube Data API...")
        results["shorts"] = upload_video(
            youtube,
            cfg,
            shorts_video,
            thumbnail,
            short_title,
            short_desc + "\n\n#Shorts",
            privacy,
        )
        print(f"  Shorts: {results['shorts'].get('status')} - {results['shorts'].get('url', '')}")

    out_path = job / "upload_youtube.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"uploadYT: wrote {out_path}")
    return all(r.get("status") == "published" for r in results.values())


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    import json

    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
