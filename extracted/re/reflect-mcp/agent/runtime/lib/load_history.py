# @scry.entry
# id: code.dispatch-load-history~c97580b5
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dispatch", "dispatch", "topic:load", "load", "scope:runtime", "runtime"]
# summary: >
#   last_day() returns the 1-minute load of every sysstat sample of the
#   last 24 hours (sadf over /var/log/sysstat/saDD), for the Settings
#   page's estimate of how often new wakes would start at a given hold
#   number. Also: sysstat, sadf, ldavg-1, load history.
# rationale: >
#   The dispatcher logs only held ticks, so it cannot say how often the
#   load was over a number other than the current one.
# applies: >
#   changing the Load gate estimate, reading the box's past load
# seeded_questions:
#   - "Where does the load gate's 24 hour share come from?"
#   - "read sysstat load history"
# @scry.entry.end
"""The box's 1-minute load over the last day, from sysstat's samples."""

from __future__ import annotations

import calendar
import subprocess
import time
from pathlib import Path

SA_DIR = Path("/var/log/sysstat")


def _sadf(path: Path) -> str:
    return subprocess.run(
        ["sadf", "-d", str(path), "--", "-q"], capture_output=True, text=True,
        timeout=5, check=True).stdout


def last_day(now: float | None = None, sa_dir: Path = SA_DIR,
             run=_sadf) -> list[float]:
    """ldavg-1 of every sample of the last 24 hours, oldest first; [] when
    sysstat keeps none here (never raises)."""
    now = time.time() if now is None else now
    out: list[float] = []
    for day in (now - 86400, now):
        path = Path(sa_dir) / time.strftime("sa%d", time.gmtime(day))
        if not path.is_file():
            continue
        try:
            lines = run(path).splitlines()
        except (OSError, subprocess.SubprocessError):
            continue
        column = None
        for line in lines:
            cells = line.lstrip("# ").split(";")
            if "ldavg-1" in cells:
                column = cells.index("ldavg-1")
                continue
            try:
                at = calendar.timegm(time.strptime(
                    cells[2], "%Y-%m-%d %H:%M:%S UTC"))
                if column is not None and now - 86400 <= at <= now:
                    out.append(float(cells[column]))
            except (ValueError, IndexError):
                continue
    return out
