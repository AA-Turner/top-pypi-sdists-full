"""Why an import row was not written, recorded where it failed.

An import skips a row it cannot write and goes on with the rest. Until
2026-12-11 the skipped rows were a bare count ("3 failed"). Which rows, and
why, was in the server log only, so a person reading the result could not
tell a path that is too long from a value of the wrong type, and could do
nothing about either.

This module is the record. The engine hands each failure here at the moment
it happens, with the row's source id and title. The failure is classified
once, from the exception and from what the collection can measure about the
item's file, and grouped by cause. A group carries a true count and a
bounded sample of rows. ``explain_failures`` then attaches a cause and the
options through the shared failure catalog (``automation/remediation.py``),
so the route, the page and the command line give one explanation.

The reason codes are the contract with
``_meta/failure-remediation/config/catalog.yaml``. Classification is of
error mechanics (which exception, which path length), never of content.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agntspace.vault.path_limits import STATE_MISSING, STATE_TOO_LONG, too_long_error

REASON_PATH_TOO_LONG = "import_row:path_too_long"
REASON_ITEM_MISSING = "import_row:item_missing"
REASON_VALUE_INVALID = "import_row:value_invalid"
REASON_FILE_LOCKED = "import_row:file_locked"
REASON_ERROR = "import_row:error"
REASON_TABLE = "import_table:error"

ROWS_SHOWN = 10  # arch:deterministic - rows listed per cause; the count beside them is the true total
_TEXT_MAX = 300  # arch:deterministic - one line of detail per row


def _clip(text: str) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= _TEXT_MAX else text[: _TEXT_MAX - 1].rstrip() + "…"


def error_text(exc: BaseException) -> str:
    """``ExceptionClass: message`` on one line, for the technical detail."""
    message = str(exc)
    if isinstance(exc, KeyError) and exc.args:
        message = str(exc.args[0])  # str(KeyError) wraps the message in quotes
    return _clip(f"{type(exc).__name__}: {message}" if message else type(exc).__name__)


def _length_note(measure: Mapping[str, Any]) -> str:
    length, limit = measure.get("length"), measure.get("limit")
    if not length or not limit:
        return ""
    if measure.get("counts") == "name":
        return f"The file name would be {length} bytes. A file name holds at most {limit}."
    return f"The path is {length} characters. This computer opens paths of up to {limit}."


def classify(
    exc: BaseException, *, item_state: Mapping[str, Any] | None = None,
) -> tuple[str, str]:
    """``(reason, note)`` for one failed row.

    ``item_state`` is what the collection measured about the row's existing
    item file (``vault.path_limits.file_state``); it is what separates an
    item that was removed from one whose path this computer cannot open.
    ``note`` is a sentence for a person, or ``""`` when the reason says it all.
    """
    state = str((item_state or {}).get("state") or "")
    if state == STATE_TOO_LONG:
        return REASON_PATH_TOO_LONG, _length_note(item_state or {})
    measured = too_long_error(exc)
    if measured is not None:
        return REASON_PATH_TOO_LONG, _length_note(measured)
    if state == STATE_MISSING and isinstance(exc, KeyError):
        return REASON_ITEM_MISSING, ""
    if isinstance(exc, PermissionError):
        return REASON_FILE_LOCKED, ""
    if isinstance(exc, ValueError):
        return REASON_VALUE_INVALID, _clip(str(exc))
    return REASON_ERROR, ""


class RowFailures:
    """The rows one import pass could not write, grouped by cause.

    Every failure is counted. Each group keeps the first ``ROWS_SHOWN`` rows
    for looking at; the group's ``count`` is exact. Unclassified errors are
    grouped by exception class as well, so two different errors are not
    explained by whichever happened first.
    """

    def __init__(self) -> None:
        self._groups: dict[tuple[str, str], dict[str, Any]] = {}
        self.total = 0

    def add(
        self, row_id: Any, title: Any, exc: BaseException, *,
        item_state: Mapping[str, Any] | None = None,
    ) -> str:
        """Record one failed row. Returns the reason it was filed under."""
        reason, note = classify(exc, item_state=item_state)
        detail = error_text(exc)
        kind = type(exc).__name__ if reason == REASON_ERROR else ""
        group = self._groups.get((reason, kind))
        if group is None:
            group = {"reason": reason, "count": 0, "rows": [], "error": detail}
            self._groups[(reason, kind)] = group
        group["count"] += 1
        self.total += 1
        if len(group["rows"]) < ROWS_SHOWN:
            # `0` is a real source id: only a missing one is blank.
            row: dict[str, Any] = {"id": "" if row_id is None else str(row_id),
                                   "title": _clip(str(title or "")), "detail": detail}
            if note:
                row["note"] = note
            group["rows"].append(row)
        return reason

    def groups(self) -> list[dict[str, Any]]:
        """The groups, the one with most rows first."""
        return sorted(self._groups.values(), key=lambda g: -g["count"])

    def into(self, summary: dict[str, Any]) -> dict[str, Any]:
        """Add ``failures`` to a pass's summary when any row failed."""
        if self._groups:
            summary["failures"] = self.groups()
        return summary


def table_failure(exc: BaseException) -> dict[str, Any]:
    """The signal for a whole table that could not be imported."""
    return {"reason": REASON_TABLE, "error": error_text(exc)}


def _groups_in(summary: Any) -> list[dict[str, Any]]:
    """Every failure group, and every failed table, in an import result."""
    found: list[dict[str, Any]] = []
    if not isinstance(summary, dict):
        return found
    for key in ("collection", "finance", "tasks"):
        part = summary.get(key)
        if not isinstance(part, dict):
            continue
        found.extend(g for g in part.get("failures") or [] if isinstance(g, dict))
        preview = part.get("preview")
        if isinstance(preview, dict):
            found.extend(g for g in preview.get("failures") or [] if isinstance(g, dict))
    for table in summary.get("tables") or []:
        if not isinstance(table, dict):
            continue
        found.extend(g for g in table.get("failures") or [] if isinstance(g, dict))
        if table.get("reason"):
            found.append(table)
    return found


def explain_failures(summary: dict[str, Any], catalog: Any | None) -> dict[str, Any]:
    """Attach ``cause`` and ``remedies`` to every failure in ``summary``.

    One catalog, one explanation: the same call serves an apply, a preview
    and a whole-database import. With no catalog the groups keep their
    reason and technical detail and nothing is invented.
    """
    from agntspace.automation.remediation import annotate_remediation

    groups = _groups_in(summary)
    if groups:
        annotate_remediation(groups, catalog, signal_keys=("reason",), error_keys=("error",))
    return summary


__all__ = [
    "REASON_ERROR",
    "REASON_FILE_LOCKED",
    "REASON_ITEM_MISSING",
    "REASON_PATH_TOO_LONG",
    "REASON_TABLE",
    "REASON_VALUE_INVALID",
    "ROWS_SHOWN",
    "RowFailures",
    "classify",
    "error_text",
    "explain_failures",
    "table_failure",
]
