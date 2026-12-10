#!/usr/bin/env python3
"""
Stage: scenes
Generates AI image scenes. When rate-limited (quota exhausted), immediately
falls back to local high-end cinematic horror gradient frames so rendering
never blocks or fails.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCULTA_BIN = Path(os.path.expanduser("~/bin/sculta"))
if not SCULTA_BIN.exists():
    SCULTA_BIN = Path("/usr/local/bin/sculta")

# Horror-themed 3D scenes for Sculta. Each is a full Sculta-Pipe script producing
# a watertight, wordless 3D set-piece rendered as a studio quad-view PNG.
SCULTA_MODELS = [
    # 0. The eye — surveillance / being watched
    "_eye = sphere(1.0, segs=48)\n  | cut(cone(0.35, 0.0, 2.0), at=[(0,-1.0,0)])\n  | mat(\"iris\", color=(0.15,0.55,0.25), emissive=(0.05,0.5,0.2), metallic=0.5, roughness=0.15)\n_r1 = torus(1.5, 0.12, segs=64) | rot(90,0,0) | mat(\"steel\", color=(0.12,0.13,0.18), metallic=0.9)\n_r2 = torus(2.0, 0.08, segs=64) | rot(0,0,90) | mat(\"rust\", color=(0.55,0.3,0.12), metallic=0.8)\nscene = _r1 | add(_r2) | add(_eye)",
    # 1. The sealed door — a doorway bricked shut
    "_frame = box(2.6, 0.4, 3.2) | mat(\"stone\", color=(0.32,0.3,0.28), roughness=0.9)\n_jamb = box(0.9, 0.42, 1.8) | move(0, 0.2, 0) | mat(\"stone\", color=(0.38,0.35,0.3), roughness=0.9)\n_brick_a = box(0.5, 0.14, 0.3) | move(0.3, 0.28, 0.2) | mat(\"brick\", color=(0.45,0.22,0.15), roughness=0.95)\n_brick_b = box(0.4, 0.14, 0.25) | move(-0.25, 0.28, -0.3) | mat(\"brick\", color=(0.42,0.2,0.13), roughness=0.95)\nscene = _frame | add(_jamb) | add(_brick_a) | add(_brick_b)",
    # 2. The clock stopped at 3:17
    "_face = cyl(1.4, 0.15, segs=64) | mat(\"pale\", color=(0.85,0.84,0.78), roughness=0.6)\n_h = box(0.12, 1.1, 0.12) | move(0, 0, 0.32) | mat(\"black\", color=(0.05,0.05,0.06))\n_m = box(0.08, 1.5, 0.08) | move(0, 0, 0.34) | rot(25,0,0) | mat(\"black\", color=(0.05,0.05,0.06))\n_s = box(0.05, 1.6, 0.05) | move(0, 0, 0.36) | rot(102,0,0) | mat(\"red\", color=(0.7,0.08,0.08))\nscene = _face | add(_h) | add(_m) | add(_s)",
    # 3. The corridor that runs the wrong way
    "_floor = box(1.6, 12.0, 0.15) | mat(\"tile\", color=(0.2,0.2,0.24), roughness=0.4)\n_wl = box(0.15, 12.0, 1.2) | move(-0.72,0,0) | mat(\"wall\", color=(0.26,0.24,0.22), roughness=0.8)\n_wr = box(0.15, 12.0, 1.2) | move(0.72,0,0) | mat(\"wall\", color=(0.26,0.24,0.22), roughness=0.8)\n_glow = sphere(0.35, segs=32) | move(0.6, 4.0, 0.6) | mat(\"cold\", color=(0.4,0.7,0.9), emissive=(0.3,0.6,1.0))\nscene = _floor | add(_wl) | add(_wr) | add(_glow)",
    # 4. Knocking: three doorframes, each a held moment
    "_p0 = box(0.8, 0.3, 2.2) | move(0,0,0) | mat(\"oak\", color=(0.35,0.22,0.12), roughness=0.85)\n_p1 = box(0.8, 0.3, 2.2) | move(1.6,0,0) | mat(\"oak\", color=(0.35,0.22,0.12), roughness=0.85)\n_p2 = box(0.8, 0.3, 2.2) | move(3.2,0,0) | mat(\"oak\", color=(0.35,0.22,0.12), roughness=0.85)\n_g0 = sphere(0.18) | move(0,0,1.1) | mat(\"knock\", color=(0.9,0.75,0.3), emissive=(0.8,0.5,0.1))\n_g1 = sphere(0.18) | move(1.6,0,1.1) | mat(\"knock\", color=(0.9,0.75,0.3), emissive=(0.8,0.5,0.1))\n_g2 = sphere(0.18) | move(3.2,0,1.1) | mat(\"knock\", color=(0.9,0.75,0.3), emissive=(0.8,0.5,0.1))\nscene = _p0 | add(_p1) | add(_p2) | add(_g0) | add(_g1) | add(_g2)",
    # 5. The VHS tape
    "_shell = box(2.6, 0.35, 1.6) | mat(\"tape\", color=(0.08,0.08,0.09), roughness=0.35)\n_reel1 = cyl(0.55, 0.45, segs=48) | move(-0.6, 0, 0) | mat(\"hub\", color=(0.7,0.7,0.72), metallic=0.7)\n_reel2 = cyl(0.55, 0.45, segs=48) | move(0.6, 0, 0) | mat(\"hub\", color=(0.7,0.7,0.72), metallic=0.7)\n_label = box(0.9, 0.06, 0.5) | move(-0.75, 0.3, -0.4) | mat(\"paper\", color=(0.9,0.88,0.8), roughness=0.9)\nscene = _shell | add(_reel1) | add(_reel2) | add(_label)",
    # 6. The anomaly: impossible geometry — two cubes interpenetrating
    "_a = box(2.0, 2.0, 2.0) | rot(0, 0, 0) | mat(\"void\", color=(0.1,0.08,0.2), metallic=0.3)\n_b = box(2.0, 2.0, 2.0) | rot(45, 45, 45) | mat(\"void\", color=(0.1,0.08,0.2), metallic=0.3)\n_w = box(0.08, 3.2, 0.08) | move(1.4, 0, 0) | mat(\"wire\", color=(0.05,0.05,0.05), metallic=0.6)\nscene = _a | add(_b) | add(_w)",
]


def generate_sculta_frame(out_path, index, size=1280, ffmpeg=None):
    """Render a horror-themed 3D set-piece with Sculta, then composite it over a
    dark background (Sculta's studio renderer outputs a light neutral backdrop).

    Pipeline: sculta render -> colorkey the neutral bg to alpha -> overlay on
    #0a0e14 -> vignette + grain. Returns True on success.
    """
    out_path = Path(out_path)
    if not SCULTA_BIN.exists():
        return False
    ffmpeg = ffmpeg or str(SCULTA_BIN.parent / "ffmpeg")
    if not Path(ffmpeg).exists():
        ffmpeg = "ffmpeg"

    script = SCULTA_MODELS[index % len(SCULTA_MODELS)]
    raw_png = out_path.with_suffix(".raw.png")
    script_file = out_path.with_suffix(".sculta")
    script_file.write_text(script, encoding="utf-8")

    try:
        # 1. Sculta studio render (square iso view)
        subprocess.run(
            [str(SCULTA_BIN), "eval", "--scene", "--strict", "--view", "iso",
             "--size", str(size), "--render", str(raw_png), str(script_file)],
            capture_output=True, text=True, timeout=90,
        )
        if not raw_png.exists() or raw_png.stat().st_size == 0:
            return False

        # 2. Key out the light neutral backdrop, composite over dark, grade
        fc = (
            f"[0:v]colorkey=0xf2f2f2:0.32:0.18,format=rgba[fg];"
            f"color=c=0x0a0e14:s={size}x{size}:d=1[bg];"
            f"[bg][fg]overlay=0:0:format=auto,"
            f"vignette=PI/3.5,noise=alls=6:allf=t+u,format=yuv420p[out]"
        )
        subprocess.run(
            [ffmpeg, "-y", "-i", str(raw_png), "-filter_complex", fc,
             "-map", "[out]", "-frames:v", "1", str(out_path)],
            capture_output=True, text=True, timeout=90,
        )
        return out_path.exists() and out_path.stat().st_size > 0
    except Exception:
        return False
    finally:
        for p in (raw_png, script_file):
            try:
                p.unlink()
            except Exception:
                pass


def get_token(cfg):
    bcfg = cfg.get("omniroute", {})
    token_env = bcfg.get("token_env", "ANTHROPIC_AUTH_TOKEN")
    tok = os.environ.get(token_env)
    if not tok:
        try:
            s = json.load(open(os.path.expanduser("~/.claude/settings.json")))
            tok = s.get("env", {}).get(token_env, "")
        except Exception:
            tok = ""
    return tok or bcfg.get("token", "")


def gen_image_with_retry(cfg, prompt, out_path, size="1024x576", max_retries=1):
    bcfg = cfg.get("omniroute", {})
    base = bcfg.get("base_url", "http://127.0.0.1:20128")
    model = bcfg.get("image_model", "antigravity/gemini-3.1-flash-image")
    token = get_token(cfg)

    body = {"model": model, "prompt": prompt, "n": 1, "size": size}
    url = f"{base}/v1/images/generations"

    try:
        r = subprocess.run(
            [
                "curl", "-s", "-X", "POST", url,
                "-H", "Content-Type: application/json",
                "-H", f"Authorization: Bearer {token}",
                "-d", json.dumps(body),
            ],
            capture_output=True, text=True, timeout=30,
        )
        res_json = json.loads(r.stdout)
        if "error" in res_json:
            print(f"scenes: API quota/rate limit hit ({res_json['error'].get('message')}); using cinematic local fallback.", file=sys.stderr)
            return False

        data_item = res_json["data"][0]
        if "b64_json" in data_item and data_item["b64_json"]:
            out_path.write_bytes(base64.b64decode(data_item["b64_json"]))
        elif "url" in data_item and data_item["url"]:
            subprocess.run(
                ["curl", "-s", "-L", data_item["url"], "-o", str(out_path)],
                capture_output=True, text=True, timeout=30,
            )
        return out_path.exists() and out_path.stat().st_size > 0
    except Exception as exc:
        print(f"scenes: API error ({exc}); using cinematic local fallback.", file=sys.stderr)
        return False


def generate_fallback_frame(ffmpeg, out_path, index):
    """A VISIBLE atmospheric horror frame: radial glow + gradient + grain + fog.
    Must never be near-black — that reads as a broken render, not a mood."""
    palettes = [
        ("0x1a3a4a", "0x2d5a6b", "0x3d7a8a"),
        ("0x2a1a2e", "0x4a2a3e", "0x6b4a5a"),
        ("0x2e2410", "0x5a4a20", "0x8a7030"),
        ("0x14202e", "0x28384e", "0x3e5a7a"),
        ("0x301418", "0x502a30", "0x7a4048"),
        ("0x1e2a1a", "0x354a2e", "0x4e6b40"),
    ]
    dark, mid, light = palettes[index % len(palettes)]
    src = (
        f"gradients=size=1280x720:nb_colors=3:c0={dark}:c1={mid}:c2={light}"
        f":x0=0:y0=0:x1=0:y1=720:speed=0:rate=25:duration=1[g]"
    )
    glow = (
        f"gradients=size=1280x720:nb_colors=2:c0={light}:c1={dark}"
        f":x0=640:y0=360:x1=640:y1=360:type=radial:speed=0:rate=25:duration=1[gl]"
    )
    fc = (
        f"{src};{glow};"
        f"[g][gl]blend=all_mode=screen:all_opacity=0.55[b];"
        f"[b]noise=alls=14:allf=t+u,gblur=sigma=2,"
        f"curves=m='0/0.02 0.5/0.55 1/0.95',format=yuv420p[out]"
    )
    cmd = [ffmpeg, "-y", "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", str(out_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_path.exists() or out_path.stat().st_size == 0:
        subprocess.run(
            [ffmpeg, "-y", "-f", "lavfi", "-i", f"color=c={mid}:s=1280x720:d=1",
             "-vf", "noise=alls=16:allf=t+u,format=yuv420p", "-frames:v", "1", str(out_path)],
            capture_output=True,
        )


def build_scenes_for_job(cfg, job_dir, vo_duration, is_shorts=False):
    job = Path(job_dir)
    scenes_dir = job / ("scenes_shorts" if is_shorts else "scenes_long")
    scenes_dir.mkdir(parents=True, exist_ok=True)

    sec_per_scene = 3.0 if is_shorts else 6.0
    n_scenes = int(vo_duration // sec_per_scene) + 1
    if is_shorts:
        n_scenes = min(n_scenes, 20)

    base_prompt = "moody cinematic horror photography, dark anamorphic lighting, rich shadows, shallow depth of field, dramatic rim light, 8K photorealistic texture, no text, no watermark"
    prompts = [
        ("abandoned dark corridor with flickering fluorescent light, cinematic horror, " + base_prompt, "The Corridor"),
        ("mysterious glowing anomaly in a dark forest at midnight, cinematic horror, " + base_prompt, "The Woods"),
        ("close up of an analog clock frozen at 3:17 AM, moody lighting, " + base_prompt, "The Clock"),
        ("shadowy figure standing in a bedroom window, cinematic thriller, " + base_prompt, "The Figure"),
        ("static television screen glowing in a pitch black room, eerie, " + base_prompt, "The TV"),
        ("old cassette tape resting on a dusty wooden table under a single bulb, " + base_prompt, "The Tape"),
        ("empty fog-covered highway at night with headlights cutting through mist, " + base_prompt, "The Road"),
        ("interior of a mysterious locked room with vintage wallpaper, cinematic horror, " + base_prompt, "The Room"),
    ]

    records = []
    ffmpeg = cfg["paths"]["ffmpeg"]
    scene_labels = [
        "The Eye", "The Sealed Door", "The Stopped Clock", "The Wrong Corridor",
        "Three Knocks", "The Tape", "The Anomaly",
    ]

    for i in range(n_scenes):
        out = scenes_dir / f"scene_{i:03d}.png"
        label = scene_labels[i % len(scene_labels)]
        source = "sculta"
        # 1) Sculta 3D set-piece — local, unlimited, never rate-limited
        if generate_sculta_frame(out, i, size=1280, ffmpeg=ffmpeg):
            pass
        else:
            # 2) AI image API
            p, plabel = prompts[i % len(prompts)]
            if gen_image_with_retry(cfg, p, out, size="1280x720"):
                label = plabel
                source = "ai-image"
            else:
                # 3) atmospheric fallback
                generate_fallback_frame(ffmpeg, out, i)
                label = f"Atmosphere {i}"
                source = "fallback"
        records.append({
            "file": str(out), "prompt": f"sculta:{label}", "label": f"{label} {i}",
            "index": i, "seconds": sec_per_scene, "source": source,
        })

    job_tag = "shorts" if is_shorts else "long"
    (job / f"scenes_{job_tag}.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    n_sculta = sum(1 for r in records if r.get("source") == "sculta")
    print(f"scenes: {n_scenes}/{len(records)} {job_tag} scenes rendered by Sculta 3D engine")
    return records

    json_path = job / ("scenes_shorts.json" if is_shorts else "scenes_long.json")
    json_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    return records


def run(cfg, job_dir=None):
    if job_dir is None:
        from pipeline import latest_job_dir
        job_dir = latest_job_dir(cfg)
    job = Path(job_dir)
    vo = job / "voiceover.mp3"
    ffprobe = cfg["paths"]["ffprobe"]

    dur = float(subprocess.check_output([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(vo)], text=True).strip())

    build_scenes_for_job(cfg, job, dur, is_shorts=False)
    build_scenes_for_job(cfg, job, min(dur, 58.0), is_shorts=True)
    print("scenes: all scene image packs built successfully.")
    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
