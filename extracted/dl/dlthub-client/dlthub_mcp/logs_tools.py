"""Read-only tools over what a job run printed.

Both tools read the stored log of the job run. The runtime stores the log after the
job run ends, so neither tool reads a job run that is still running.
"""

from __future__ import annotations

# Python internals
from collections import deque
from dataclasses import dataclass
from typing import Optional

# Current package
from dlthub_dlt_shim import Annotated
from dlthub_dlt_shim.mcp_context import TEnvironmentArgument, with_mcp_tool_telemetry
from dlthub_mcp._access import CONTEXT_READ
from dlthub_mcp._client import tool, workspace
from dlthub_mcp._log_search import MAX_MATCHES, LogSearchResult, search

#: Default number of trailing lines returned, and the maximum.
LOG_LINES = 200
MAX_LOG_LINES = 5_000


@dataclass(frozen=True)
class RunLogTail:
    """The end of the log of a job run.

    Attributes:
        run_id: The job run the lines came from.
        lines: The trailing lines, oldest first.
        first_line_number: The 1-based position of ``lines[0]`` in the whole
            log, so a quote can be placed. ``None`` when the log is empty.
        total_lines: How many lines the log holds.
        truncated: Whether earlier lines exist above ``lines``.
    """

    run_id: str
    lines: tuple[str, ...]
    first_line_number: int | None
    total_lines: int
    truncated: bool


@with_mcp_tool_telemetry()
@tool
def dlthub_get_job_run_logs(
    job_run_id: str,
    max_lines: int = LOG_LINES,
    environment: TEnvironmentArgument = None,
) -> Annotated[RunLogTail, CONTEXT_READ]:
    """Get the last lines of the log of a job run, where tracebacks usually are.

    The result gives the position of the lines, the total line count and whether
    earlier lines exist. The runtime stores the log only after the job run ends.
    `dlthub_grep_job_run_logs` searches the whole log.

    Args:
        job_run_id: Job run ID from `dlthub_list_job_runs`.
        max_lines: Trailing lines, at most 5000.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The tail of the log.

    Raises:
        Exception: A ``ToolError`` when the job run has no stored log yet.
    """
    limit = max(1, min(max_lines, MAX_LOG_LINES))
    kept: deque[str] = deque(maxlen=limit)
    total = 0
    for line in workspace().job_runs.get(id=job_run_id).logs():
        kept.append(line.content)
        total += 1
    return RunLogTail(
        run_id=job_run_id,
        lines=tuple(kept),
        first_line_number=total - len(kept) + 1 if kept else None,
        total_lines=total,
        truncated=total > len(kept),
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_grep_job_run_logs(
    job_run_id: str,
    pattern: str,
    ignore_case: bool = False,
    invert: bool = False,
    word: bool = False,
    line_regexp: bool = False,
    fixed: bool = False,
    count_only: bool = False,
    context: int = 0,
    before: Optional[int] = None,
    after: Optional[int] = None,
    max_matches: int = MAX_MATCHES,
    environment: TEnvironmentArgument = None,
) -> Annotated[LogSearchResult, CONTEXT_READ]:
    """Search the whole stored log of a job run with a Python regex, like grep.

    Each match carries its 1-based line number. The match count is exact, also when
    the tool returns fewer matches. The tool refuses POSIX classes such as
    `[[:digit:]]`. The runtime stores the log only after the job run ends.

    Args:
        job_run_id: Job run ID from `dlthub_list_job_runs`.
        pattern: Python regex, or a literal with `fixed`.
        ignore_case: grep -i.
        invert: grep -v.
        word: grep -w.
        line_regexp: grep -x.
        fixed: grep -F.
        count_only: grep -c.
        context: grep -C, at most 50.
        before: grep -B, at most 50. Overrides `context`.
        after: grep -A, at most 50. Overrides `context`.
        max_matches: Matches to return, at most 2000. `match_count` stays exact.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The matches and the exact total.

    Raises:
        Exception: A ``ToolError`` when the pattern is unusable or too slow to
            finish, or the job run has no stored log yet.
    """
    lines = [line.content for line in workspace().job_runs.get(id=job_run_id).logs()]
    return search(
        job_run_id,
        lines,
        pattern,
        ignore_case=ignore_case,
        invert=invert,
        word=word,
        line_regexp=line_regexp,
        fixed=fixed,
        count_only=count_only,
        before=context if before is None else before,
        after=context if after is None else after,
        max_matches=max_matches,
    )


__tools__ = (dlthub_get_job_run_logs, dlthub_grep_job_run_logs)
