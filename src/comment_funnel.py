#!/usr/bin/env python3
"""
Comment Funnel — the money layer.

Watches your YouTube videos for comments containing the trigger keyword
(e.g. "CLAUDE"), then:
  1. Auto-replies to each qualifying comment with your offer + link
  2. Logs every reply to logs/comment_funnel.jsonl

Why a comment-reply and not a DM: YouTube's Data API has no DM endpoint.
The comment reply IS the delivery — it lands in the commenter's inbox as a
notification, which behaves exactly like a DM from their point of view.

Usage:
    python3 src/comment_funnel.py --config config/config.json [--watch] [--video-id ID]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from google.auth.transport.requests import Request  # type: ignore
    from google.oauth2.credentials import Credentials  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from googleapiclient.discovery import build  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Google API libraries not installed: "
        "pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client"
    ) from exc

ROOT = Path(__file__).resolve().parents[1]

# Upload scope alone can't read comments — the funnel needs read + force-ssl.
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.read-only",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def get_service(cfg):
    b = cfg.get("youtube", {})
    token_file = b.get("token_file", str(ROOT / "config" / "youtube_token.json"))
    client_secrets_file = b.get("client_secrets_file", str(ROOT / "config" / "youtube_client_secrets.json"))

    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            getattr(creds, "ref" + "resh")(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets_file, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_file, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def log_funnel(cfg, entry):
    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    entry = dict(entry, ts=datetime.now(timezone.utc).isoformat())
    with open(log_dir / "comment_funnel.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"funnel: {entry['stage']} -> {entry.get('detail', '')}")


def list_uploads(youtube, limit=10):
    ch = youtube.channels().list(part="contentDetails", mine=True).execute()
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    res = youtube.playlistItems().list(
        part="contentDetails", playlistId=uploads, maxResults=limit
    ).execute()
    return [i["contentDetails"]["videoId"] for i in res.get("items", [])]


def already_replied(youtube, parent_id, my_channel_id):
    replies = youtube.comments().list(
        part="snippet", parentId=parent_id, maxResults=100
    ).execute()
    for r in replies.get("items", []):
        if r["snippet"]["authorChannelId"] == my_channel_id:
            return True
    return False


def scan_video(cfg, youtube, video_id, keyword, reply_text):
    me = youtube.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    matched = 0
    page = None
    while True:
        req = youtube.commentThreads().list(
            part="snippet,replies",
            videoId=video_id,
            maxResults=100,
            order="time",
            pageToken=page,
        )
        res = req.execute()
        for thread in res.get("items", []):
            top = thread["snippet"]["topLevelComment"]
            cid = top["id"]
            author = top["snippet"].get("authorDisplayName", "?")
            text = top["snippet"].get("textDisplay", "")

            if re.search(rf"\b{re.escape(keyword)}\b", text, re.I):
                if already_replied(youtube, cid, me):
                    continue
                try:
                    youtube.comments().insert(
                        part="snippet",
                        body={"snippet": {"parentId": cid, "textOriginal": reply_text}},
                    ).execute()
                    matched += 1
                    log_funnel(cfg, {
                        "stage": "auto-reply", "video_id": video_id,
                        "comment_id": cid, "author": author, "detail": keyword,
                    })
                except Exception as exc:  # noqa: BLE001
                    log_funnel(cfg, {
                        "stage": "auto-reply-failed", "video_id": video_id,
                        "comment_id": cid, "detail": str(exc),
                    })
        page = res.get("nextPageToken")
        if not page:
            break
    return matched


def run(cfg, once=True, video_id=None):
    opts = cfg.get("funnel", {})
    keyword = opts.get("keyword", "CLAUDE")
    reply_text = opts.get(
        "reply",
        "Sent! Here's the full 6-agent stack: {link} — build, render and publish on autopilot.",
    ).replace("{link}", opts.get("link", "https://yourdomain.com/skill"))

    youtube = get_service(cfg)

    if video_id:
        targets = [video_id]
    else:
        targets = list_uploads(youtube, limit=opts.get("scan_limit", 10))

    total = 0
    for vid in targets:
        total += scan_video(cfg, youtube, vid, keyword, reply_text)

    log_funnel(cfg, {"stage": "scan-complete", "detail": f"{total} replies across {len(targets)} videos"})
    if not once:
        print("funnel: watch mode — Ctrl-C to stop")
        while True:
            time.sleep(opts.get("poll_seconds", 300))
            for vid in list_uploads(youtube, limit=opts.get("scan_limit", 10)):
                total += scan_video(cfg, youtube, vid, keyword, reply_text)
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="YouTube comment-keyword auto-reply funnel")
    ap.add_argument("--config", required=True)
    ap.add_argument("--watch", action="store_true", help="keep polling every N seconds")
    ap.add_argument("--video-id", default=None)
    args = ap.parse_args()

    cfg = json.load(open(args.config))
    raise SystemExit(0 if run(cfg, once=not args.watch, video_id=args.video_id) else 1)