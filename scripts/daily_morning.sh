#!/usr/bin/env bash
#
# Auto-YouTube daily morning runner.
# Triggered by launchd every morning. Discovers 20 trending reels/topics,
# picks the best niche, produces a long-form video + Shorts/Reels, and
# uploads to YouTube and Instagram — fully unattended.
#
# Launchd plist: com.parth.autoyoutube.daily.plist (see setup_schedule.sh)
#
set -euo pipefail

ROOT="$HOME/auto-youtube"
PY="$HOME/.pyenv/shims/python3"
CONFIG="$ROOT/config/config.json"
LOG="$ROOT/logs/daily_morning.log"
CLAUDE_BIN="${CLAUDE_BIN:-claude}"

mkdir -p "$ROOT/logs"

log() {
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"
}

log "=== Daily morning run started ==="

if [ ! -f "$CONFIG" ]; then
  log "ERROR: $CONFIG not found. Copy config.template.json to config.json first."
  exit 1
fi

# Step 1: Run the multi-agent trend research + content pipeline via Claude.
# This discovers 20 trending reels, selects the best niche, writes the script,
# and hands off to the production pipeline.
log "Step 1: Running trend research + content pipeline via Claude Agent Teams..."
"$CLAUDE_BIN" --print \
  "You are running the Auto-YouTube daily morning pipeline.

TASK: Find 20 trending reels/topics for today, pick the best niche, and produce a full video.

You have these tools available:
- DataForSEO MCP (dataforseo): live Google Trends, YouTube SERP, keyword volume
- WebSearch: search the web for trending reels
- The claude-youtube skill at ~/.claude/skills/youtube/ with sub-skills:
  /youtube ideate, /youtube shorts, /youtube script, /youtube seo, /youtube metadata
- The ig-reel skill at ~/.claude/skills/ig-reel/ for Instagram Reel scripts
- The ig-repurpose skill at ~/.claude/skills/ig-repurpose/ for cross-platform
- The auto-youtube pipeline at ~/auto-youtube/src/pipeline.py

STEPS:
1. Use DataForSEO (kw_data_google_trends_explore, serp_youtube_organic_live_advanced) + WebSearch to find 20 trending topics/reels for today. If DataForSEO MCP is not configured, fall back to WebSearch only.
2. Select the single best niche/topic from the 20 — highest trend momentum, good for short-form video.
3. Use /youtube shorts + /youtube script to write a narrated script for a 10-min long-form + 60s Shorts version.
4. Use ig-reel to write an Instagram Reel script for the same topic.
5. Save the chosen topic and script to ~/auto-youtube/output/<job>/topic.json and script.txt
6. Then run: python3 ~/auto-youtube/src/pipeline.py --config ~/auto-youtube/config/config.json
   (This will voiceover, assemble, make shorts, thumbnail, upload to YouTube + Instagram.)
7. Report: the 20 trends found, the niche selected, script location, upload results.

Use Agent Teams (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1) to coordinate parallel agents for steps 1-4. Report all findings.
" 2>&1 | tee -a "$LOG"

log "=== Daily morning run completed ==="
