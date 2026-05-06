# Vendored from agentmail-to/agentmail-newsletter-digest (MIT) — see LICENSE.
#
# What was kept: the `is_digest_due` function (pure stdlib datetime math) that
# decides whether the cron tick is past the user's wake time AND today's
# digest hasn't already been sent.
#
# What was dropped: everything that talked to Anthropic or the AgentMail
# Python SDK (`compose_digest` / `send_digest` tool-use loop, the JSON
# `newsletter_cache.py` file). The Valet template handles persistence in
# `MEMORY.md` and composition in the agent's SOUL workflow, so the helper
# only needs to answer one question: "is it time to fire the digest?"
#
# Adapted: timezone handling — the upstream used naive `datetime.now()` in
# the agent's process timezone. This helper takes an explicit IANA `--tz`
# (defaults to UTC) so the cron channel can compare wake time against the
# user's intended local time regardless of where the runtime is.
"""
Newsletter-digest scheduling helper.

Used by the cron channel to decide whether the daily digest should fire on
this tick:

    python3 skills/digest/digest_helpers.py is-due \\
      --last-sent 2026-05-04T08:00:00+00:00 \\
      --wake-time 08:00 \\
      --tz America/Los_Angeles

Exits 0 if the digest is due, 1 otherwise. Prints the reason on stderr.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from typing import Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9 fallback
    ZoneInfo = None  # type: ignore[assignment]


def is_digest_due(
    wake_time_str: str,
    last_sent_iso: Optional[str],
    tz_name: str = "UTC",
    now: Optional[datetime] = None,
) -> bool:
    """Return True if the daily digest should fire on this tick.

    Past `wake_time_str` (HH:MM) in the user's timezone today AND today's
    digest hasn't already been sent (i.e. `last_sent_iso` is not on the
    same calendar day in the user's timezone).
    """
    try:
        wh, wm = wake_time_str.strip().split(":")
        wake_h, wake_m = int(wh), int(wm)
    except Exception:
        wake_h, wake_m = 8, 0

    tz = timezone.utc
    if ZoneInfo is not None:
        try:
            tz = ZoneInfo(tz_name)
        except Exception:
            tz = timezone.utc

    now_local = (now or datetime.now(timezone.utc)).astimezone(tz)
    today_str = now_local.strftime("%Y-%m-%d")

    if last_sent_iso:
        try:
            last_sent_local = datetime.fromisoformat(last_sent_iso).astimezone(tz)
            if last_sent_local.strftime("%Y-%m-%d") == today_str:
                return False
        except Exception:
            # Malformed last_sent — treat as never-sent.
            pass

    return (now_local.hour, now_local.minute) >= (wake_h, wake_m)


def _main() -> int:
    parser = argparse.ArgumentParser(
        description="Newsletter-digest scheduling helpers.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    is_due = sub.add_parser(
        "is-due",
        help="Exit 0 if the digest is due now, 1 otherwise.",
    )
    is_due.add_argument(
        "--wake-time",
        required=True,
        help="Local wake time in HH:MM (e.g. 08:00).",
    )
    is_due.add_argument(
        "--last-sent",
        default=None,
        help="ISO 8601 timestamp of the last successful digest send. Omit if never sent.",
    )
    is_due.add_argument(
        "--tz",
        default="UTC",
        help="IANA timezone name (e.g. America/Los_Angeles). Default UTC.",
    )

    args = parser.parse_args()

    if args.cmd == "is-due":
        due = is_digest_due(
            wake_time_str=args.wake_time,
            last_sent_iso=args.last_sent,
            tz_name=args.tz,
        )
        if due:
            print("digest is due", file=sys.stderr)
            return 0
        print("digest not due (already sent today or before wake time)", file=sys.stderr)
        return 1

    return 2


if __name__ == "__main__":
    sys.exit(_main())
