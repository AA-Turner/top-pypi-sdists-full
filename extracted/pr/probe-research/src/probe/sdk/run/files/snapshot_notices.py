"""What a code snapshot says on the terminal: whether the run's code is tracked (agent feedback D64), and the files it
held back as possible keys (D14 b)."""

from __future__ import annotations

import shlex
import sys
from typing import Any

from probe.generated.code_state import (
    SET_BY_HAND,
    describe_code_fix,
    describe_code_state,
    describe_data_references,
    is_code_warning,
    make_agent_fix,
)
from probe.generated.hold_reasons import describe_where

from ....foundation.safe_warn import safe_warn as _diagnostics
from ...capture import code as _snapshot
from ...capture.code.diff import CodeSnapshot
from ...held_files import KEPT_BY_REASON, make_allow_command, make_skip_command
from ...keep_secrets import KEEP_SECRETS_ENV


def warn_code_state(code: CodeSnapshot, run_ref: str) -> None:
    """Say that this run's code cannot be rebuilt, and what fixes it; or that a commit somebody named was taken
    unchecked. Nothing when it is tracked."""
    state = code.state
    what = describe_code_state(state.state, state.reason, state.is_checked, code.is_set_by_hand)
    if is_code_warning(state.state):
        fix = describe_code_fix(state.state, shlex.quote(run_ref), state.reason, code.is_set_by_hand, code.build_record_code())
        _diagnostics.warn(f"probe: {what}. To fix: {make_agent_fix(fix)}.", stacklevel=3)
    elif state.state == SET_BY_HAND:
        _diagnostics.warn(f"probe: {what}.", stacklevel=3)


def print_data_note(code: CodeSnapshot) -> None:
    """One line about the data that is not saved, none without any. Not a warning: a run's code is whole without it."""
    said = describe_data_references([file.to_record() for file in code.changed_files if file.is_data_reference])
    if not said or not _diagnostics.streams_allowed():
        return
    try:
        print(f"probe: {said}", file=sys.stderr, flush=True)
    except (OSError, ValueError):  # a closed stderr is no reason to fail a run
        pass


def warn_credential_skips(
    skipped: list[dict[str, Any]], allowed: list[dict[str, Any]], *, run_ref: str | None = None
) -> None:
    """Say, once, what code capture left out that the person would not expect:
    a file WITHHELD because its content or its path looks like a credential or
    the opt-in policy keeps it, and any TRACKED
    file stopped by name or content (a committed file missing from a capture
    breaks its restore), each with the commands that settle it (D14 b, FO-3);
    and, on its own line, what was let through. An untracked `.env`
    skipped by name is expected and stays in the record only. Rule names and
    line numbers only, never a value."""
    _warn_released(allowed)
    hits = [s for s in skipped if s.get("found_in") == "content"]
    slow = [s for s in skipped if s.get("found_in") == "scan_time"]
    other = [s for s in skipped if s.get("found_in") in ("path", "policy")]
    tracked = [s for s in skipped if s.get("tracked") and s.get("found_in") in (None, "name")]
    if not hits and not tracked and not slow and not other:
        return

    def _join_names(items: list) -> str:
        shown = ", ".join(str(s.get("path")) for s in items[:10])
        return shown + (f" (+{len(items) - 10} more)" if len(items) > 10 else "")

    parts = []
    if hits:
        rules = sorted({str(r) for s in hits for r in s.get("rules") or ()})
        marked = [dict(s, path=_format_hit(s)) for s in hits]
        parts.append(
            f"withheld {len(hits)} file(s) whose contents look like a credential "
            f"({', '.join(rules)}): {_join_names(marked)}. A snapshot stores exact bytes and "
            "never redacts, so these were not uploaded"
        )
    if tracked:
        parts.append(
            f"left out {len(tracked)} tracked file(s) whose NAME marks a credential: "
            f"{_join_names(tracked)}; restoring this run will not rebuild them"
        )
    if slow:
        parts.append(
            f"withheld {len(slow)} file(s) whose credential scan could not finish in "
            f"time: {_join_names(slow)}. Unscanned bytes are never uploaded; raise "
            f"{_snapshot.FILE_SCAN_BUDGET_ENV} / {_snapshot.SNAPSHOT_SCAN_BUDGET_ENV} "
            "(seconds, 0 = no limit) to scan them"
        )
    if other:
        marked = [dict(s, path=f"{s.get('path')} ({_snapshot.describe_hold(s)})") for s in other]
        parts.append(f"withheld {len(other)} file(s): {_join_names(marked)}")
    held = hits + tracked + slow + other
    stale = [str(s.get("path")) for s in held if s.get("allowed_earlier")]
    first = str(held[0].get("path"))
    fix = (
        f" Not a key: `{make_allow_command(run_ref, first)}` uploads it (one file per command), and"
        f' {KEEP_SECRETS_ENV}="<why>" on the job uploads them all, except one in a key folder (`secrets/`, `.ssh/`):'
        " only `allow-file` sends that. A real key: move it to an environment variable or a gitignored file, rotate it,"
        f" and `{make_skip_command(run_ref, first)}` leaves it out for good."
    )
    if stale:
        fix += f" {', '.join(stale[:10])}: allowed earlier at other bytes: run `probe run allow-file` again."
    _diagnostics.warn(
        "probe: code capture " + "; and ".join(parts) + ". All are listed as skipped "
        "on the run's code snapshot." + fix,
        stacklevel=3,
    )


def _warn_released(allowed: list[dict[str, Any]]) -> None:
    """One line for the held files let through, by a line that pins them (D14 d) or by the run's keep-secrets reason: every
    release shows on the run. Said before any upload runs (or with none at all), so it never claims one."""
    for is_by_reason, because in (
        (False, "`.probeallow` or `.git/info/probeallow` pins their bytes"), (True, f"the run keeps secrets (`{KEEP_SECRETS_ENV}`)")
    ):
        paths = [str(a.get("path")) for a in allowed if (a.get("how") == KEPT_BY_REASON) is is_by_reason]
        if not paths:
            continue
        shown = ", ".join(paths[:10]) + (f" (+{len(paths) - 10} more)" if len(paths) > 10 else "")
        _diagnostics.warn(
            f"probe: code capture let {len(paths)} file(s) held back as possible keys through, because {because}: {shown}",
            stacklevel=4,
        )


def _format_hit(skip: dict) -> str:
    """`bonds.py (tracked, lines 12, 40)`, `runs.tar.gz (in "src/a.py" line 3)`: a withheld file with where its hits
    are, never what they are (D4)."""
    notes = ["tracked"] if skip.get("tracked") else []
    if where := describe_where(skip):
        notes.append(where)
    return f"{skip.get('path')} ({', '.join(notes)})" if notes else str(skip.get("path"))
