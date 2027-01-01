# <!-- @scry.entry
# id: code.file-fingerprint~ec963370
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:etag", "etag",
#        "topic:imports", "imports", "file-fingerprint"]
# summary: >
#   file_fingerprint(paths): the mtime and size of each path, "-" for a
#   missing one, joined into one string. The dashboard's cheap "has this
#   changed" check. It lives in agent/lib so a module below the API can
#   use it without loading the agent.dashboard.api package, whose
#   __init__ imports every router. agent/dashboard/api/http.py imports it
#   from here. Also: fingerprint, mtime_ns, ETag input, change check,
#   slow first import, import of agent.dashboard.api.http.
# rationale: >
#   Importing the helper from agent.dashboard.api.http cost about 0.7 s
#   inside the first voice ask of a process.
# applies: >
#   checking whether files changed, importing file_fingerprint from a
#   module outside agent/dashboard/api
# seeded_questions:
#   - "Where is file_fingerprint?"
#   - "file fingerprint mtime size dashboard"
# @scry.entry.end -->
"""A cheap change check over a set of files. Imports nothing of reflect."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable


def file_fingerprint(paths: Iterable[Path]) -> str:
    """mtime and size of each path; "-" for a missing one. Cheap."""
    out = []
    for p in paths:
        try:
            st = Path(p).stat()
            out.append(f"{st.st_mtime_ns}:{st.st_size}")
        except OSError:
            out.append("-")
    return "|".join(out)
