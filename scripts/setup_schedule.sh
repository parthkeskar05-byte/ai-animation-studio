#!/usr/bin/env bash
# set up automatic daily scheduling for the auto-youtube pipeline.
# chooses launchd on macOS (preferred) and falls back to crontab.
set -euo pipefail

ROOT="$HOME/auto-youtube"
PY="$HOME/.pyenv/shims/python3"
CONFIG="$ROOT/config/config.json"
PLIST="$HOME/Library/LaunchAgents/com.parth.autoyoutube.daily.plist"

echo "==> Auto-YouTube scheduler setup"
echo "root: $ROOT"
echo "config: $CONFIG"

if [ ! -f "$CONFIG" ]; then
  echo "ERROR: $CONFIG not found. Copy config.template.json to config.json and fill it in first."
  exit 1
fi

# Prefer launchd on macOS (survives reboots, no cron permission issues).
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.parth.autoyoutube.daily</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PY</string>
    <string>$ROOT/src/pipeline.py</string>
    <string>--config</string>
    <string>$CONFIG</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key><integer>9</integer>
    <key>Minute</key><integer>0</integer>
  </dict>
  <key>StandardOutPath</key>
  <string>$ROOT/logs/launchd.out</string>
  <key>StandardErrorPath</key>
  <string>$ROOT/logs/launchd.err</string>
  <key>RunAtLoad</key><false/>
</dict>
</plist>
PLIST

echo "==> Installing launchd agent: $PLIST"
launchctl bootout gui/$(id -u) "com.parth.autoyoutube.daily" 2>/dev/null || true
launchctl bootstrap gui/$(id -u) "$PLIST"
launchctl enable gui/$(id -u)/"com.parth.autoyoutube.daily"
launchctl kickstart -k gui/$(id -u)/"com.parth.autoyoutube.daily" 2>/dev/null || true

echo "==> Done. Pipeline will run daily at 09:00 via launchd."
echo "    Run manually anytime with:"
echo "      $PY $ROOT/src/pipeline.py --config $CONFIG"
