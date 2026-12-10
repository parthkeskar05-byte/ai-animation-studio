#!/usr/bin/env python3
"""
Stage: schedule
Write a next-run marker so cron / launchd knows when the pipeline last ran
and when it is due next. This is the "fully automatic" heartbeat.

Reads:  config.json (scheduling.cron)
Writes: output/last_run.json
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from croniter import croniter  # type: ignore
except ImportError:  # pragma: no cover - croniter optional
    croniter = None

ROOT = Path(__file__).resolve().parents[1]


def run(cfg):
    sched = cfg.get("scheduling", {})
    cron_expr = sched.get("cron", "0 9 * * *")
    now = datetime.now(timezone.utc)

    next_run = None
    if croniter:
        try:
            base = croniter.get_prev(cron_expr, now) if False else now
            next_run = croniter(cron_expr, now).get_next(datetime)
        except Exception:
            next_run = None

    marker = {
        "last_run_ts": now.isoformat(),
        "cron": cron_expr,
        "next_run_utc": next_run.isoformat() if next_run else None,
    }

    out_dir = Path(cfg["paths"]["workDir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "last_run.json"
    out_path.write_text(json.dumps(marker, indent=2), encoding="utf-8")
    print(f"schedule: wrote {out_path} next_run={marker['next_run_utc']}")
    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    import json
    cfg = json.load(open(cfg_path))
    raise SystemExit(0 if run(cfg) else 1)
