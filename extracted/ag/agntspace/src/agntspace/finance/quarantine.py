"""Finance receipt quarantine — list / restore / delete + count.

The finance inbox watcher parks receipts it can't extract (after
``_MAX_RETRIES`` failures) into ``finance/inbox/quarantine/`` with a
``.reason.txt`` sidecar (see ``automation/finance_inbox_watcher.py``). That
folder on disk is the ONE observability substrate that survives everything —
it does not depend on the LLM, a connected channel, an open web UI, or the
proactive-outreach cooldown. This module surfaces it so a persistent,
LLM-independent "N receipts need attention" signal can be shown on the
dashboard + /finance, and so the user can one-click restore (retry) or
delete a parked receipt.

Pure functions over ``VaultPaths`` — no service state, no LLM, fully
unit-testable. The 2026-07-05 incident (2 Google invoices quarantined by a
Gemini rate limit with zero user-facing signal) is exactly what this closes:
the failure WAS logged (high-importance activity event + sidecar) but nothing
durable and passive ever surfaced it.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agntspace.vault.paths import VaultPaths

log = logging.getLogger(__name__)

# Mirror the watcher's constant — the parked-receipt directory name.
_QUARANTINE_DIRNAME = "quarantine"
_REASON_SUFFIX = ".reason.txt"


class QuarantineError(ValueError):
    """Raised for a bad filename or an impossible restore/delete request."""


def _safe_name(filename: str) -> str:
    """Reject anything that isn't a bare filename.

    Path-traversal guard: the API takes a filename from the URL, so a
    ``..`` / slash / backslash / absolute path could escape the quarantine
    directory and move or delete an arbitrary file. Only a plain basename is
    ever valid here.
    """
    name = (filename or "").strip()
    if not name:
        raise QuarantineError("empty filename")
    if name != Path(name).name:
        raise QuarantineError(f"invalid filename: {filename!r}")
    if name in (".", "..") or "/" in name or "\\" in name or "\x00" in name:
        raise QuarantineError(f"invalid filename: {filename!r}")
    if name.endswith(_REASON_SUFFIX):
        raise QuarantineError("reason sidecars are not restorable")
    return name


def _quarantine_dir(vault_paths: VaultPaths) -> Path:
    return vault_paths.resolve(f"finance/inbox/{_QUARANTINE_DIRNAME}")


def _inbox_dir(vault_paths: VaultPaths) -> Path:
    return vault_paths.resolve("finance/inbox")


def _parse_reason(sidecar: Path) -> tuple[str, str, str]:
    """Return ``(failure_kind, human_reason, suggested_action)`` from a sidecar.

    ``suggested_action`` is the ``What to do:`` line — the model's advice for
    THIS receipt, which the watcher has always written and this reader used to
    drop on the floor. It is more specific than any catalog rule (which can
    only speak about the failure KIND), so it is surfaced first.

    Best-effort — a missing/unreadable sidecar yields empty strings so the
    listing never fails just because the sidecar is absent.
    """
    try:
        text = sidecar.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "", "", ""
    kind = ""
    reason = ""
    action = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("Failure kind:"):
            kind = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("Reason:") and not reason:
            reason = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("What to do:") and not action:
            action = stripped.split(":", 1)[1].strip()
    if not reason:
        # Fall back to the first non-empty line (the "quarantined after N
        # attempts" header) so the user always sees SOMETHING actionable.
        for line in text.splitlines():
            if line.strip():
                reason = line.strip()
                break
    # The watcher writes the literal string "unknown" when the failure carried
    # no advice; surfacing that as guidance would be worse than silence.
    if action.lower() == "unknown":
        action = ""
    return kind, reason, action


def list_quarantined(vault_paths: VaultPaths) -> list[dict]:
    """List parked receipts (newest first). Never raises — a missing dir
    yields ``[]``.

    Each entry: ``{filename, size, quarantined_at (iso), failure_kind,
    reason}``. Reason sidecars, subdirectories (e.g. ``unsupported/``), and
    dotfiles are skipped — only restorable receipt files are returned.
    """
    qdir = _quarantine_dir(vault_paths)
    if not qdir.is_dir():
        return []
    items: list[dict] = []
    try:
        entries = list(qdir.iterdir())
    except OSError:
        log.debug("Could not read quarantine dir %s", qdir, exc_info=True)
        return []
    for entry in entries:
        if not entry.is_file():
            continue
        if entry.name.startswith(".") or entry.name.endswith(_REASON_SUFFIX):
            continue
        try:
            st = entry.stat()
            mtime = st.st_mtime
            size = st.st_size
        except OSError:
            mtime = 0.0
            size = 0
        kind, reason, action = _parse_reason(
            entry.with_name(entry.name + _REASON_SUFFIX)
        )
        items.append({
            "filename": entry.name,
            "size": size,
            "quarantined_at": datetime.fromtimestamp(mtime, tz=UTC).isoformat() if mtime else "",
            "failure_kind": kind,
            "reason": reason,
            "suggested_action": action,
        })
    # Newest first — the receipt the user most likely just dropped.
    items.sort(key=lambda d: d["quarantined_at"], reverse=True)
    return items


def count_quarantined(vault_paths: VaultPaths) -> int:
    """Cheap count of parked receipts — drives the dashboard badge. Never
    raises; a missing dir is ``0``."""
    qdir = _quarantine_dir(vault_paths)
    if not qdir.is_dir():
        return 0
    try:
        return sum(
            1 for e in qdir.iterdir()
            if e.is_file() and not e.name.startswith(".") and not e.name.endswith(_REASON_SUFFIX)
        )
    except OSError:
        return 0


def discard_reason_sidecar(receipt_path: Path) -> bool:
    """Drop the ``.reason.txt`` describing ``receipt_path``. Returns whether
    one was actually there.

    A sidecar explains why ONE named file is parked, so the instant that file
    leaves the folder — restored, deleted, or re-filed somewhere else entirely
    by the agent — it describes something that is not there. An orphan is
    worse than no sidecar at all: it is a failure explanation for a file the
    user can no longer see, which is the opposite of what Rule 26 asks a
    reason to be.

    Takes the RECEIPT's path rather than a directory + name so every caller
    that moves a file can pass the source it just moved from, wherever that
    was. ``restore``/``delete`` had grown byte-identical copies of this block;
    the agent's re-file path was about to be the third, and it is the one that
    can move a file OUT of quarantine to an arbitrary destination — the case
    the other two never covered.

    Best-effort by design: the caller's move has already succeeded, so a
    sidecar we cannot unlink must never turn that success into an error.
    """
    sidecar = receipt_path.with_name(receipt_path.name + _REASON_SUFFIX)
    try:
        existed = sidecar.is_file()
        sidecar.unlink(missing_ok=True)
        return existed
    except OSError:
        log.debug(
            "Could not remove quarantine sidecar for %s", receipt_path.name, exc_info=True,
        )
        return False


def restore_quarantined(vault_paths: VaultPaths, filename: str) -> dict:
    """Move a parked receipt back to ``finance/inbox/`` so the watcher retries
    it, and remove its stale ``.reason.txt`` sidecar.

    The watcher clears its per-file fail counter when it quarantines (see
    ``FinanceInboxWatcher._quarantine`` → ``_fail_counts.pop``), so a restored
    file retries from attempt 0 rather than instantly re-quarantining.

    Raises ``QuarantineError`` for a bad name / missing source / inbox
    collision (we never silently clobber an in-flight inbox file).
    """
    name = _safe_name(filename)
    qdir = _quarantine_dir(vault_paths)
    src = qdir / name
    if not src.is_file():
        raise QuarantineError(f"not in quarantine: {name}")
    inbox = _inbox_dir(vault_paths)
    inbox.mkdir(parents=True, exist_ok=True)
    dest = inbox / name
    if dest.exists():
        raise QuarantineError(f"a file named {name} is already in the inbox")
    src.rename(dest)
    discard_reason_sidecar(src)
    return {"restored": True, "filename": name, "destination": f"finance/inbox/{name}"}


def delete_quarantined(vault_paths: VaultPaths, filename: str) -> dict:
    """Permanently delete a parked receipt + its sidecar. Destructive — the
    caller (route/CLI) is responsible for confirmation.

    Raises ``QuarantineError`` for a bad name / missing file.
    """
    name = _safe_name(filename)
    qdir = _quarantine_dir(vault_paths)
    target = qdir / name
    if not target.is_file():
        raise QuarantineError(f"not in quarantine: {name}")
    target.unlink()
    discard_reason_sidecar(target)
    return {"deleted": True, "filename": name}


__all__ = [
    "QuarantineError",
    "count_quarantined",
    "delete_quarantined",
    "discard_reason_sidecar",
    "list_quarantined",
    "restore_quarantined",
]
