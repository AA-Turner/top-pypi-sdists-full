"""One search of the agent tools: the pattern checked here and matched by `matcher` in a process with a time limit."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from action_platform.core.ai.tools.base import Refused, ToolResult

MATCHER = Path(__file__).with_name("matcher.py")
SECONDS = 10.0

Entry = tuple[str, str | None, str | None]


def check(pattern: str) -> None:
    try:
        re.compile(pattern)
    except re.error as e:
        raise Refused(f"not a regular expression: {e}") from e


def search(
    pattern: str, files: Sequence[Entry], limit: int, max_bytes: int
) -> ToolResult:
    """Each entry is the label shown, then the file to read or its text."""
    request = {
        "pattern": pattern,
        "files": files,
        "limit": limit,
        "max_bytes": max_bytes,
    }

    try:
        done = subprocess.run(
            [sys.executable, "-I", "-S", str(MATCHER)],
            input=json.dumps(request),
            capture_output=True,
            encoding="utf-8",
            timeout=SECONDS,
        )
    except subprocess.TimeoutExpired as e:
        raise Refused(
            "the search took too long; use a simpler pattern or a narrower path"
        ) from e

    if done.returncode != 0:
        raise Refused("the search could not run; use a simpler pattern")

    hits = [
        f"{name}:{number}: {line}" for name, number, line in json.loads(done.stdout)
    ]

    if len(hits) >= limit:
        return ToolResult(
            True, "\n".join(hits) + "\n[more matches cut]", f"{limit}+ match(es)"
        )

    return ToolResult(True, "\n".join(hits) or "no match", f"{len(hits)} match(es)")
