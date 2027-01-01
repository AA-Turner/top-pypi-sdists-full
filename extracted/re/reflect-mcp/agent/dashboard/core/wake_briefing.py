# @scry.entry
# id: code.dashboard-wake-briefing-read~02f75c75
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:wake-briefing", "wake-briefing",
#        "briefing", "topic:api", "api", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Reads the briefing a wake was started with for the dashboard:
#   briefing.md in the wake's folder, and the briefing.attempt-<N>.md
#   files of its earlier sessions, newest first. A file that does not
#   resolve inside the wake's folder is not read. Also: GET
#   /api/v1/tracks/{track}/wakes/{wake}/briefing, Briefing tab,
#   wake_briefing, started_before, BRIEFINGS_SINCE.
# rationale: >
#   A briefing holds message text, so the dashboard serves only these
#   named files from a wake folder it has already looked up.
# applies: >
#   changing what the wake view's Briefing tab reads, adding another
#   file of a wake folder to the dashboard
# seeded_questions:
#   - "How does the dashboard read a wake's briefing.md?"
#   - "wake briefing API path guard"
# depends_on:
#   - "code.wake-briefing-file~b6a91bdc"
# @scry.entry.end
"""A wake's briefing.md and the briefings of its earlier sessions."""
from __future__ import annotations

import re
from pathlib import Path

from agent.runtime.lib.briefing_file import FILE_NAME

#: Wakes keep their briefing from 0.10.1142; a wake id that sorts before
#: this started before that, so a missing file is expected.
BRIEFINGS_SINCE = "2026-12-26T20-53"

_EARLIER = re.compile(r"briefing\.attempt-(\d+)\.md")


def _inside(path: Path, folder: Path) -> bool:
    """A regular file that is in ``folder`` itself, links followed."""
    try:
        return path.is_file() and path.resolve().parent == folder.resolve()
    except OSError:
        return False


def briefing_files(folder: Path) -> tuple[Path | None, list[tuple[int, Path]]]:
    """(the latest session's briefing or None, [(session, file)] of the
    earlier sessions, newest first)."""
    latest = folder / FILE_NAME
    earlier = []
    for p in folder.glob("briefing.attempt-*.md"):
        m = _EARLIER.fullmatch(p.name)
        if m and _inside(p, folder):
            earlier.append((int(m[1]), p))
    return latest if _inside(latest, folder) else None, sorted(earlier, reverse=True)


def started_before(wake: str) -> bool:
    return wake[:len(BRIEFINGS_SINCE)] < BRIEFINGS_SINCE
