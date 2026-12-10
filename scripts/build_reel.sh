#!/usr/bin/env bash
# Batch-build every reel listed in config/reels_all.json.
# Each reel: voiceover (word-timed) -> story.ts rewrite -> Remotion render -> mux.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="/opt/anaconda3/bin/python3"
SPEC="$ROOT/config/reels_all.json"

echo "==> batch reel build"
n=$("$PY" -c "import json; print(len(json.load(open('$SPEC'))))")
echo "specs: $n"

i=0
for slug in $("$PY" -c "import json,sys; [sys.stdout.write(s['slug']+'\n') for s in json.load(open('$SPEC'))]"); do
  i=$((i + 1))
  echo ""
  echo "=== [$i/$n] $slug ==="
  out="$ROOT/remotion/out"
  if [ -f "$out/$slug.mp4" ]; then
    echo "already exists, skipping: $out/$slug.mp4"
    continue
  fi
  spec_file="$ROOT/config/one_$slug.json"
  "$PY" - "$spec_file" "$slug" <<'PYEOF'
import json, sys
out, slug = sys.argv[1], sys.argv[2]
specs = json.load(open(out.replace("one_" + slug, "reels_all")))
one = [s for s in specs if s["slug"] == slug][0]
json.dump(one, open(out, "w"), indent=2)
PYEOF
  "$PY" "$ROOT/scripts/build_reel.py" --spec "$spec_file"
done

echo ""
echo "==> done. reels:"
ls -lh "$ROOT/remotion/out"/reel_*.mp4