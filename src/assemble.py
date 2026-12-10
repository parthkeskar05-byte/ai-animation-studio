#!/usr/bin/env python3
"""
Stage: assemble
Build the long-form 16:9 YouTube video with:
- Animated gradient background (no black screens)
- On-screen title card at start
- Key-phrase text overlays throughout
- Background music mixed under voiceover

Reads:  output/<job>/voiceover.mp3, script.txt
Writes: output/<job>/video_long.mp4
"""

import json
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def get_video_duration(path, ffprobe):
    """Get the duration of a media file in seconds."""
    dur = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(dur)


def extract_key_phrases(script_text, max_phrases=5):
    """Extract key phrases from the script for on-screen display."""
    sentences = re.split(r'(?<=[.!?])\s+', script_text.replace('\n', ' '))
    phrases = []
    for s in sentences:
        s = s.strip()
        if 10 <= len(s) <= 120:
            # Remove problematic characters for ffmpeg drawtext
            s = s.replace("'", "").replace('"', "").replace(":", " ").replace("@", "")
            s = re.sub(r'[^\w\s.,!-]', '', s).strip()
            if 5 <= len(s) <= 100:
                phrases.append(s)
    return phrases[:max_phrases]


def generate_background_music(out_path, duration, ffmpeg):
    """Generate a subtle ambient music track using ffmpeg sine tones."""
    if out_path.exists():
        return str(out_path)
    # Use a single sine with tremolo for a pleasant ambient bed
    cmd = [
        ffmpeg, "-y",
        "-f", "lavfi", "-i", f"sine=frequency=262:sample_rate=44100:duration={duration}",
        "-f", "lavfi", "-i", f"sine=frequency=330:sample_rate=44100:duration={duration}",
        "-filter_complex",
        f"[0:a]volume=0.08,tremolo=f=0.3:d=0.6[m1];"
        f"[1:a]volume=0.05,tremolo=f=0.5:d=0.4[m2];"
        f"[m1][m2]amix=inputs=2:duration=longest,"
        f"volume=0.6,afade=t=in:st=0:d=2,afade=t=out:st={max(0, duration-3)}:d=3[aout]",
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", "128k",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return str(out_path)


def assemble_video(cfg, job):
    """Assemble the long-form video with all visual elements."""
    ffmpeg = cfg["paths"]["ffmpeg"]
    ffprobe = cfg["paths"]["ffprobe"]
    vcfg = cfg["video"]["longForm"]
    width, height, fps = vcfg["width"], vcfg["height"], vcfg["fps"]

    voiceover = job / "voiceover.mp3"
    script_path = job / "script.txt"

    vo_dur = get_video_duration(voiceover, ffprobe)
    target_dur = int(min(cfg["video"]["longForm"]["targetDurationSec"], vo_dur + 5))

    title_text = cfg["channel"]["name"]
    key_phrases = []
    if script_path.exists():
        text = script_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        if lines:
            title_text = lines[0][:60]
        key_phrases = extract_key_phrases(text, max_phrases=4)

    music_path = job / "music_ambient.m4a"
    generate_background_music(music_path, target_dur, ffmpeg)

    # Build text overlays — reel style: bold hook, hype body, CTA
    text_filters = []

    # HOOK: big bold title in first 3 seconds (reel-style hook)
    niche = cfg.get("channel", {}).get("niche", "")
    channel_name = cfg.get("channel", {}).get("name", "").replace("@", "")
    hook_text = re.sub(r'[^\w\s.-]', '', title_text.replace("@", ""))[:40]
    if len(hook_text) < 30:
        hook_text = "Wait for it..."
    text_filters.append(
        f"drawtext=text='{hook_text}':fontsize=72:fontcolor=yellow:"
        f"borderw=4:bordercolor=black@0.8:"
        f"x=(w-text_w)/2:y=h*0.15:"
        f"enable='between(t,0,3)'"
    )

    # Subtitle under hook
    if niche:
        text_filters.append(
            f"drawtext=text='{niche}':fontsize=36:fontcolor=white@0.9:"
            f"x=(w-text_w)/2:y=h*0.15+90:"
            f"enable='between(t,0,3)'"
        )

    # Key phrases as body content (spaced across middle)
    if key_phrases:
        phrase_start = 4
        phrase_gap = max(4, (target_dur - phrase_start - 4) / max(len(key_phrases), 1))
        for i, phrase in enumerate(key_phrases):
            start = phrase_start + i * phrase_gap
            clean = re.sub(r"[^a-zA-Z0-9\s.,!-]", "", phrase)[:70]
            text_filters.append(
                f"drawtext=text='{clean}':fontsize=52:fontcolor=white:"
                f"borderw=3:bordercolor=black@0.6:"
                f"x=(w-text_w)/2:y=h*0.5:"
                f"enable='between(t,{start:.1f},{start + min(6, phrase_gap):.1f})'"
            )

    # CTA: "Comment X" style keyword at the end (like the viral reels)
    cta_keyword = "SUBSCRIBE"
    text_filters.append(
        f"drawtext=text='Comment {cta_keyword}':fontsize=56:fontcolor=yellow:"
        f"borderw=3:bordercolor=black@0.8:"
        f"x=(w-text_w)/2:y=h*0.6:"
        f"enable='between(t,{target_dur - 4},{target_dur})'"
    )
    if channel_name:
        text_filters.append(
            f"drawtext=text='{channel_name}':fontsize=40:fontcolor=white@0.7:"
            f"x=w/2-text_w/2:y=h*0.6+70:"
            f"enable='between(t,{target_dur - 4},{target_dur})'"
        )

    # Chain all overlays
    chained = ",".join(text_filters)

    # Build multi-color xfade background
    # Use 4-5 color segments with 1s crossfade transitions between them
    colors = ["0x1a1a2e", "0x162447", "0x1b1b2f", "0x0f3460", "0x1a1a2e"]
    seg_dur = target_dur // len(colors)  # ~10s each for 50s video
    xfade_dur = 1  # 1 second crossfade

    # Build xfade chain: [0:v]xfade[1:v]->[t1]; [t1]xfade[2:v]->[t2]; etc
    # Each color segment is a separate lavfi input
    # Colors are inputs 0 to len(colors)-1
    xfade_chain = ""
    prev = "[0:v]"
    for i in range(1, len(colors)):
        # Next color starts at (i * seg_dur - xfade_dur)
        offset = i * seg_dur - xfade_dur
        out_label = f"[t{i}]" if i < len(colors) - 1 else "[bg]"
        xfade_chain += f"{prev}[{i}:v]xfade=transition=fade:duration={xfade_dur}:offset={offset}{out_label};"
        prev = out_label

    # Append text overlays after the background chain
    video_filter = xfade_chain + f"[bg]{chained}[vout]"

    # Audio: voiceover is input N (after all color inputs), music is input N+1
    n_colors = len(colors)
    vo_idx = n_colors  # voiceover input index
    music_idx = n_colors + 1  # music input index
    audio_filter = (
        f"[{vo_idx}:a]volume=1.5[vo];[{music_idx}:a]volume=0.3[music];"
        f"[vo][music]amix=inputs=2:duration=first[aout]"
    )
    full_filter = f"{video_filter};{audio_filter}"

    out_path = job / "video_long.mp4"

    # Build inputs: N color segments + voiceover + music
    color_inputs = []
    for c in colors:
        color_inputs += ["-f", "lavfi", "-i", f"color=c={c}:s={width}x{height}:d={seg_dur + xfade_dur}:r={fps}"]
    cmd = [
        ffmpeg, "-y",
        *color_inputs,
        "-i", str(voiceover),
        "-i", str(music_path),
        "-filter_complex", full_filter,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libopenh264", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(target_dur),
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    print(f"assemble: wrote {out_path} ({target_dur}s, gradient bg + captions + music)")
    return True


def run(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found under workDir.")
    job = jobs[-1]
    voiceover = job / "voiceover.mp3"
    if not voiceover.exists():
        print(f"assemble: no voiceover.mp3 in {job}; skipping", file=sys.stderr)
        return False
    return assemble_video(cfg, job)


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
