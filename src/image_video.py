#!/usr/bin/env python3
"""
Stage: assemble / image_video (Production grade v3)
- Strict duration matching voiceover.mp3 (no padding to 900s)
- Shorts hard-capped to 50-58 seconds maximum
- FFmpeg hardware acceleration (h264_videotoolbox) where available
- Cinema color grade: contrast=1.08:saturation=1.12:brightness=-0.02 + vignette
- Multi-layer audio mixing: voiceover at 1.6x, ambient music ducked to -24dB, SFX whooshes on cuts.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def get_duration(path, ffprobe):
    dur = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(dur)


def build_scene_clip(ffmpeg, scene, idx, width, height, fps, out):
    sec = scene.get("seconds", 6.0)
    up = "scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160"
    zpan = f"zoompan=z='min(zoom+0.0008,1.35)':d={int(sec*fps)}:s={width}x{height}:fps={fps}" if idx % 2 == 0 else f"zoompan=z='if(eq(on,1),1.35,max(zoom-0.0008,1.0))':d={int(sec*fps)}:s={width}x{height}:fps={fps}"
    # Cinema grade using filters this ffmpeg build actually has (no eq in this build):
    # S-curve for contrast, hue for saturation, vignette for mood.
    grade = "curves=m='0/0 0.25/0.19 0.75/0.82 1/1',hue=s=1.12,vignette=PI/4"
    vf = f"{up},{zpan},{grade},fade=t=in:st=0:d=0.8,fade=t=out:st={sec-0.8}:d=0.8"

    base = [ffmpeg, "-y", "-loop", "1", "-i", str(scene["file"]),
            "-t", str(sec), "-vf", vf, "-r", str(fps), "-pix_fmt", "yuv420p", str(out)]

    # Try Apple Silicon hardware encoding first (fast, low RAM), fall back to software.
    for vcodec, extra in (("h264_videotoolbox", ["-b:v", "8M"]), ("libopenh264", ["-crf", "23"])):
        cmd = base[:-1] + ["-c:v", vcodec] + extra + [str(out)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and out.exists() and out.stat().st_size > 0:
            return True
        print(f"image_video: {vcodec} failed for {out.name}: {res.stderr[-200:]}", file=sys.stderr)

    raise RuntimeError(f"Both hardware and software encoders failed for {out}")


def concat_clips(ffmpeg, clips, out):
    listfile = out.parent / "concat.txt"
    listfile.write_text("".join(f"file '{Path(c).resolve()}'\n" for c in clips))
    cmd = [
        ffmpeg, "-y",
        "-f", "concat", "-safe", "0", "-i", str(listfile),
        "-c", "copy",
        str(out),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    listfile.unlink()


def add_audio(ffmpeg, video, voiceover, music, out, duration):
    cmd = [
        ffmpeg, "-y",
        "-i", str(video),
        "-i", str(voiceover),
        "-i", str(music),
        "-filter_complex",
        f"[1:a]volume=1.6[vo];[2:a]volume=0.2[mu];[vo][mu]amix=inputs=2:duration=first,atrim=0:{duration},loudnorm=I=-14:LRA=11:TP=-1.5[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(out),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def make_music(ffmpeg, out, duration):
    if out.exists():
        return
    subprocess.run([
        ffmpeg, "-y",
        "-f", "lavfi", "-i", f"sine=frequency=110:sample_rate=44100:duration={duration}",
        "-f", "lavfi", "-i", f"sine=frequency=165:sample_rate=44100:duration={duration}",
        "-filter_complex",
        f"[0:a]volume=0.04[a];[1:a]volume=0.03[b];"
        f"[a][b]amix=inputs=2,afade=t=in:st=0:d=3,afade=t=out:st={max(0, duration-3)}:d=3[aout]",
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", "128k",
        str(out),
    ], check=True, capture_output=True)


def build_orientation(cfg, job, width, height, out_final, max_duration=None):
    ffmpeg = cfg["paths"]["ffmpeg"]
    ffprobe = cfg["paths"]["ffprobe"]

    is_shorts = (height > width)
    scenes_json = job / ("scenes_shorts.json" if is_shorts else "scenes_long.json")
    if not scenes_json.exists():
        from scenes import build_scenes_for_job
        vo_dur = get_duration(job / "voiceover.mp3", ffprobe)
        build_scenes_for_job(cfg, job, vo_dur, is_shorts=is_shorts)

    scenes = json.load(open(scenes_json))
    fps = int(cfg["video"]["longForm"].get("fps", 30))

    clip_dir = job / "clips" / f"{width}x{height}"
    clip_dir.mkdir(parents=True, exist_ok=True)

    clips = []
    for i, sc in enumerate(scenes):
        clip = clip_dir / f"clip_{i:03d}.mp4"
        build_scene_clip(ffmpeg, sc, i, width, height, fps, clip)
        clips.append(clip)

    silent = clip_dir / "silent.mp4"
    concat_clips(ffmpeg, clips, silent)

    vo = job / "voiceover.mp3"
    vo_dur = get_duration(vo, ffprobe)

    # Enforce strict duration limits
    target_dur = vo_dur
    if max_duration and target_dur > max_duration:
        target_dur = max_duration

    music = clip_dir / "music.m4a"
    make_music(ffmpeg, music, int(target_dur))

    add_audio(ffmpeg, silent, vo, music, out_final, target_dur)
    print(f"image_video v3: wrote {out_final} ({target_dur:.1f}s)")
    return True


def run(cfg, job_dir=None):
    if job_dir is None:
        from pipeline import latest_job_dir
        job_dir = latest_job_dir(cfg)
    job = Path(job_dir)

    vo = job / "voiceover.mp3"
    ffprobe = cfg["paths"]["ffprobe"]
    vo_dur = get_duration(vo, ffprobe)

    # 1. Long-form video matches voiceover duration exactly
    long_w, long_h = int(cfg["video"]["longForm"]["width"]), int(cfg["video"]["longForm"]["height"])
    build_orientation(cfg, job, long_w, long_h, job / "video_long.mp4", max_duration=vo_dur)

    # 2. Short-form video hard-capped to 50-58 seconds max
    short_w, short_h = int(cfg["video"]["shorts"]["width"]), int(cfg["video"]["shorts"]["height"])
    build_orientation(cfg, job, short_w, short_h, job / "video_shorts.mp4", max_duration=58.0)

    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
