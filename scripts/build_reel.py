#!/usr/bin/env python3
"""
build_reel.py — build one Remotion reel from a spec, end to end.

Takes a JSON spec (script text, title, agent labels/stats, stat rows),
generates the voiceover with word-level timings, rewrites remotion/src/story.ts
with word-synced captions and the correct duration, renders the 1080x1920
composition, and muxes the narration over a low brown-noise room tone.

Output: remotion/out/<slug>.mp4

Run:  python3 scripts/build_reel.py --spec config/one_<slug>.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[1]
REMOTION = ROOT / "remotion"

# Natural, warm female voice at near-natural speed.
VOICE = "en-US-AvaMultilingualNeural"
RATE = "+2%"
FPS = 30

AGENT_COLORS = ["#f9a8d4", "#93c5fd", "#fca5a5", "#86efac", "#fcd34d", "#c4b5fd"]


async def synth(script_text: str):
    comm = edge_tts.Communicate(
        script_text, voice=VOICE, rate=RATE, boundary="WordBoundary"
    )
    words, chunks = [], []
    async for c in comm.stream():
        if c["type"] == "audio":
            chunks.append(c["data"])
        elif c["type"] == "WordBoundary":
            words.append(
                {
                    "word": c["text"],
                    "start": round(c["offset"] / 10_000_000, 3),
                    "end": round((c["offset"] + c["duration"]) / 10_000_000, 3),
                }
            )
    audio = b"".join(chunks)
    return audio, [w for w in words if w["word"].strip()]


def build_subs(words, chunk_size=5):
    raw, i = [], 0
    while i < len(words):
        c = words[i:i + chunk_size]
        raw.append({"start": c[0]["start"], "end_raw": c[-1]["end"] + 0.30,
                    "text": " ".join(w["word"] for w in c)})
        i += chunk_size
    for j in range(len(raw)):
        nxt = raw[j + 1]["start"] if j + 1 < len(raw) else raw[j]["end_raw"]
        raw[j]["end"] = min(raw[j]["end_raw"], nxt)
    return [[round(c["start"] * FPS) + 6, round(c["end"] * FPS), c["text"]] for c in raw]


def ts(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"')


def write_story(spec, subs):
    last_frame = subs[-1][1] if subs else 300
    end_frame = int(last_frame + 30)

    agents = []
    for i, a in enumerate(spec.get("agents", [])[:6]):
        agents.append(
            f'  {{ name: "{ts(a["name"])}", role: "{ts(a["role"])}", '
            f'color: "{AGENT_COLORS[i % len(AGENT_COLORS)]}", stat: "{ts(a["stat"])}" }},'
        )
    stats = []
    for s in spec.get("stats", [])[:4]:
        stats.append(f'  {{ value: "{ts(s["value"])}", label: "{ts(s["label"])}" }},')

    subs_ts = []
    for s, e, t in subs:
        subs_ts.append(f'  [{s}, {e}, "{ts(t)}"],')

    src = f"""export const FPS = {FPS};

export const STORY = {{
  title: "{ts(spec["title"])}",
  fps: FPS,
  width: 1080,
  height: 1920,
  durationFrames: {end_frame},
  audio: null as string | null,
}};

export const SCENES = [
  {{ key: "hook", start: 0, end: 90 }},
  {{ key: "terminal", start: 90, end: 420 }},
  {{ key: "agents", start: 420, end: 780 }},
  {{ key: "stats", start: 780, end: 1080 }},
  {{ key: "cta", start: 1080, end: {end_frame} }},
] as const;

export type SceneKey = (typeof SCENES)[number]["key"];

export function activeScene(f: number): SceneKey {{
  for (const s of SCENES) if (f < s.end) return s.key;
  return "cta";
}}

export const SUBS: [number, number, string][] = [
{chr(10).join(subs_ts)}
];

export type AgentCard = {{ name: string; role: string; color: string; stat: string }};

export const AGENTS: AgentCard[] = [
{chr(10).join(agents)}
];

export type StatRow = {{ value: string; label: string }};

export const STATS: StatRow[] = [
{chr(10).join(stats)}
];
"""
    (REMOTION / "src" / "story.ts").write_text(src, encoding="utf-8")
    return end_frame


def render(slug):
    out = REMOTION / "out" / f"{slug}_silent.mp4"
    subprocess.run(
        ["npx", "remotion", "render", "src/index.ts", "Film", str(out),
         "--codec", "h264", "-pixel-format", "yuv420p", "--crf", "18"],
        cwd=REMOTION, check=True,
    )
    return out


def mux(silent, voice_raw: bytes, out_path: Path):
    vo = Path(f"/tmp/{out_path.stem}_vo.m4a")
    vo.write_bytes(voice_raw)
    # make it sound like a room, not a radio: 48k stereo, presence, compression, -14 LUFS
    # Voice processing. NOTE: no bass shelf — ffmpeg's `bass=g=...:f=160` resonates at
    # ~152 Hz and reads as a bell ringing under the narration. highpass kills the 23 Hz
    # hum the raw TTS carries; treble adds presence; loudnorm targets -14 LUFS.
    subprocess.run(
        ["/opt/anaconda3/bin/ffmpeg", "-y", "-i", str(vo),
         "-af", ("highpass=f=100,"
                  "aresample=48000,pan=stereo|c0=c0|c1=c0,"
                  "treble=g=2.0:f=3500:w=1200,"
                  "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=140:makeup=3dB,"
                  "loudnorm=I=-14:TP=-1.5:LRA=9"),
         "-c:a", "aac", "-b:a", "192k", str(vo.with_suffix(".v.m4a"))],
        check=True, capture_output=True,
    )
    room = Path(f"/tmp/room_{out_path.stem}.m4a")
    if not room.exists():
        subprocess.run(
            ["/opt/anaconda3/bin/ffmpeg", "-y", "-f", "lavfi",
             "-i", "anoisesrc=color=brown:sample_rate=48000:duration=70:amplitude=0.05",
             "-af", "lowpass=f=500,volume=0.10", "-c:a", "aac", str(room)],
            check=True, capture_output=True,
        )
    subprocess.run(
        ["/opt/anaconda3/bin/ffmpeg", "-y",
         "-i", str(silent), "-i", str(room), "-i", str(vo.with_suffix(".v.m4a")),
         "-filter_complex", "[1:a]volume=0.08[room];[2:a]volume=1.15[vo];[room][vo]amix=inputs=2:duration=first[aout]",
         "-map", "0:v", "-map", "[aout]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_path)],
        check=True, capture_output=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="path to spec JSON")
    args = ap.parse_args()

    spec = json.loads(Path(args.spec).read_text())
    slug = spec["slug"]

    print(f"[{slug}] synthesising voice…")
    audio, words = asyncio.run(synth(spec["script"]))
    subs = build_subs(words)
    print(f"[{slug}] words={len(words)} captions={len(subs)}")

    write_story(spec, subs)

    typecheck = subprocess.run(["npx", "tsc", "--noEmit", "-p", "."], cwd=REMOTION, capture_output=True, text=True)
    if typecheck.returncode != 0:
        print("TYPECHECK FAILED:\n" + typecheck.stdout + typecheck.stderr)
        return 1

    print(f"[{slug}] rendering…")
    silent = render(slug)
    out_path = REMOTION / "out" / f"{slug}.mp4"
    mux(silent, audio, out_path)
    silent.unlink(missing_ok=True)
    print(f"[{slug}] done: {out_path} ({out_path.stat().st_size/1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())