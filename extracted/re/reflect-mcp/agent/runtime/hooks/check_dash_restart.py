# @scry.entry
# id: code.hook-check-dash-restart~f7d32178
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:hooks", "hooks", "topic:dashboard", "dashboard", "restart", "topic:voice-asks", "voice-asks", "scope:runtime", "runtime"]
# summary: >
#   PreToolUse hook on Bash: a session that runs inside reflect-dash (a voice
#   ask, a reflect chat) may not run systemctl restart or stop on reflect-dash
#   itself, which would kill it before it replies. The refusal names
#   bin/reflect-dash-restart, which schedules the restart outside the
#   dashboard. Sessions elsewhere are not touched. Also: ask kills itself,
#   exit 143, systemctl --user restart reflect-dash, check_dash_restart.
# rationale: >
#   On 2026-12-29 an ask ran the restart the originator asked for, died with
#   exit 143 and lost the link it was to send.
# applies: >
#   reading a refused systemctl command, restarting the dashboard from an ask
#   or chat, changing the dashboard restart guard
# seeded_questions:
#   - "Why was my systemctl restart reflect-dash refused?"
#   - "ask restart dashboard hook"
# @scry.entry.end
"""Refuse a raw dashboard restart from a session the restart would kill."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

# systemctl at the start of a command (not inside a quoted argument), with a
# verb that stops the unit, naming reflect-dash and no longer unit name.
_RAW = re.compile(
    r"(?:^|[;&|(\n])[ \t]*(?:\w+=\S*[ \t]+)*(?:(?:sudo|timeout[ \t]+\S+)[ \t]+)?"
    r"systemctl[ \t]+(?:-\S+[ \t]+)*"
    r"(?:restart|stop|try-restart|reload-or-restart|kill)[ \t]+"
    r"(?:[^\s;&|]+[ \t]+)*?reflect-dash(?:\.service)?(?=$|[\s;&|)])"
)

_MESSAGE = (
    "Refused: this session runs inside reflect-dash, so this command would kill "
    "it before it replies. Run bin/reflect-dash-restart --reason \"<why>\" "
    "instead: it schedules the restart outside the dashboard and returns at once."
)


def inside_dashboard() -> bool:
    if os.environ.get("REFLECT_ASK_ID"):
        return True
    try:
        lines = Path("/proc/self/cgroup").read_text().splitlines()
    except OSError:
        return False
    return any(line.rstrip().endswith("/reflect-dash.service") for line in lines)


def refusal(tool_name: str, tool_input: dict, *, inside: bool) -> str | None:
    if not inside or tool_name != "Bash":
        return None
    return _MESSAGE if _RAW.search(str(tool_input.get("command") or "")) else None


def main() -> None:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        msg = refusal(payload.get("tool_name", ""), payload.get("tool_input") or {},
                      inside=inside_dashboard())
    except Exception:  # noqa: BLE001 — a broken hook must not stop every call
        sys.exit(0)
    if msg:
        print(msg, file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
