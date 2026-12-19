#!/usr/bin/env python3
"""Daily watchdog: dispatch the report workflow if today's run hasn't landed.

Registered as a Windows scheduled task "TASK-Schedule Watchdog" (07:00
Asia/Taipei daily, StartWhenAvailable, battery-safe settings; per machine —
re-register on every new dev host, see CLAUDE.md) — the belt to the cron's
suspenders. GitHub scheduled runs are best-effort and queue
delays grew to 4.8-6.7h through Nov 2026 (12-01 never fired before 13:00
Taipei); this check guarantees the day's reports exist: when no run in
today's Taipei calendar day is in progress or already green, fire a
workflow_dispatch (dispatches start immediately — no queue).

A "covered" day is any schedule/dispatch/push run that started after
midnight Taipei and is in_progress OR concluded success — push runs build
reports too, so a green push run counts. Cancelled/failed runs do NOT
count (the 11-30 timeout cancellation would have triggered a re-dispatch).

Usage:
  python scripts/watchdog_dispatch.py [--dry-run]

Exit 0 = covered or dispatched; exit 1 = could not determine status.
Log: <repo>/output/watchdog.log (output/ is gitignored).
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from core.scheduler_base import today_str  # noqa: E402  (Taipei-aware)

# Daily Reports runs ONLY: the repo-wide /actions/runs list also holds the
# Report Watchdog's own green runs, which counted as "covered" (12-17..12-19).
_RUNS_URL = ("https://api.github.com/repos/Galen-Chu/TASK-Schedule/"
             "actions/workflows/daily_reports.yml/runs?per_page=20")
_DISPATCH_URL = ("https://api.github.com/repos/Galen-Chu/TASK-Schedule/"
                 "actions/workflows/daily_reports.yml/dispatches")


def _log(msg):
    line = f"{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} [watchdog] {msg}"
    print(line)
    try:
        os.makedirs(os.path.join(_REPO, "output"), exist_ok=True)
        with open(os.path.join(_REPO, "output", "watchdog.log"), "a",
                  encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def _token():
    """CI runs pass the ephemeral GITHUB_TOKEN (permissions: actions:write);
    local runs reuse the git credential (same source as sessions)."""
    env = os.environ.get("GITHUB_TOKEN")
    if env:
        return env
    out = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n",
        capture_output=True, text=True, cwd=_REPO, timeout=30)
    for line in out.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    raise RuntimeError("no GITHUB_TOKEN env and git credential fill "
                       "returned no token")


def _api(url, token, method="GET", body=None):
    req = urllib.request.Request(
        url, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.status, resp.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true",
                    help="report the decision without dispatching")
    ap.add_argument("--force", action="store_true",
                    help="dispatch even when the day looks covered (test path)")
    args = ap.parse_args()

    # Midnight Taipei (today_str is Taipei-aware) expressed in UTC
    taipei_now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    taipei_midnight = taipei_now.replace(hour=0, minute=0, second=0,
                                         microsecond=0)
    # taipei_midnight is already tz-aware (+08:00); converting is enough. The old
    # extra "- 8h" moved the cutoff to 16:00 Taipei the day before, so the
    # previous evening's runs counted as today's coverage.
    cutoff_utc = taipei_midnight.astimezone(dt.timezone.utc)

    try:
        token = _token()
        _, raw = _api(_RUNS_URL, token)
        runs = json.loads(raw)["workflow_runs"]
    except Exception as exc:  # noqa: BLE001
        _log(f"CHECK FAILED ({exc}); giving up — no dispatch")
        return 1

    covered = None
    for r in runs:
        started = dt.datetime.fromisoformat(
            r["run_started_at"].replace("Z", "+00:00"))
        if started < cutoff_utc or r["event"] not in (
                "schedule", "workflow_dispatch", "push"):
            continue
        if r["status"] == "in_progress":
            covered = f"in-progress run {r['id']} ({r['event']})"
            break
        if r["conclusion"] == "success":
            covered = f"green run {r['id']} ({r['event']})"

    if covered and not args.force:
        _log(f"{today_str()} covered by {covered} — no action")
        return 0

    _log(f"{today_str()} NOT covered (cutoff {cutoff_utc.isoformat()}) — "
         + ("DRY-RUN would dispatch" if args.dry_run else "dispatching"))
    if args.dry_run:
        return 0
    try:
        status, _ = _api(_DISPATCH_URL, token, method="POST",
                         body={"ref": "main", "inputs": {}})
        _log(f"dispatch HTTP {status}")
        return 0 if status == 204 else 1
    except Exception as exc:  # noqa: BLE001
        _log(f"dispatch failed: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
