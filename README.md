# AI Animation Studio — 6 Agents, One Workflow

Turn one line of text into a finished, narrated, published video. Six agents run the
stack: **Director → Writer → Character → Animator → Editor → Publisher**.

Every frame is drawn in code (React + TypeScript + SVG via Remotion) — no video model,
no stock footage, no rate limits, no black frames.

```
research → script → voiceover → [story.ts] → Remotion render → mux → publish
```

## What's here

| Path | What it is |
|------|------------|
| `remotion/` | The code-to-video engine. `src/Film.tsx` is the vertical reel composition |
| `scripts/build_reel.py` | Build **one** reel from a JSON spec, end to end |
| `scripts/build_reel.sh` | Batch-build every reel in `config/reels_all.json` |
| `scripts/daily_morning.sh` | Full daily run: research → publish |
| `src/` | The long-form pipeline (voiceover, scenes, assembly, upload) |
| `src/comment_funnel.py` | Comment-keyword auto-reply funnel |
| `docs/landing.html` | The offer page your CTA links to |

## Quick start

```bash
# 1. deps
pip install edge-tts
cd remotion && npm install && cd ..

# 2. one reel
python3 scripts/build_reel.py --spec config/one_reel_automated_job.json

# 3. the whole batch
bash scripts/build_reel.sh

# 4. publish to YouTube (private by default)
python3 src/upload_youtube_api.py config/config.json
```

## The reel format

A 1080×1920 vertical video built from five scenes, each with its own motion:

- **Hook (0–3s)** — bold type springing up over an ambient grid
- **Terminal (3–14s)** — macOS-style terminal that types itself, character by character,
  with a blinking cursor and coloured output
- **Agents (14–26s)** — six cards stacking in with staggered spring physics
- **Stats (26–36s)** — counted-up 96pt numbers in a 2×2 grid
- **CTA (36–45s)** — glowing comment-button with a pulsing shadow

Captions are burned in from **word-level timestamps** captured while the
voiceover is generated, so text lands exactly on the word (not eyeballed),
and every chunk is clamped so captions never overlap.

## Configuration

Copy the template and fill it in — **nothing secret is ever committed**:

```bash
cp config/template.json config/config.json
```

The YouTube publisher needs one-time OAuth:

1. Google Cloud Console → enable **YouTube Data API v3**
2. Create OAuth credentials, type **Desktop app**
3. Save the JSON as `config/youtube_client_secrets.json`
4. Run `python3 src/upload_youtube_api.py config/config.json` once —
   it opens a browser, you approve, and the token is saved to `config/youtube_token.json`

## License

MIT. Do whatever you want with it.