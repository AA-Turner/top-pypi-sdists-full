"""Are hook moves still owed (SHIM-V2 V7)? One rule for the service, its children and every CLI, and the moves
child's answer that settles them (its twins: `cli/install/upgrade/moves_alone.py` writes it, `service/updater/
hook_moves.py` reads it).

Stdlib only, nothing outside this folder: the service's start path reads it (its import budget), and so does every
agent's move-up.
"""

from __future__ import annotations

import contextlib
import enum
import json
from collections.abc import Iterator


class _StrEnum(str, enum.Enum):  # noqa: UP042 -- enum.StrEnum is 3.11+
    """3.11's `enum.StrEnum`, derived here: `compat` (and its tomllib) is off the service's start path, and an older
    process mid-swap holds `vocabularies` without its copy (`tests/test_midswap_imports.py`)."""

    __str__ = str.__str__
    __format__ = str.__format__


#: The updater state's key for the version whose hook moves are owed (`Updater.take_followup`, or
#: `Updater._mark_moves_owed` after an update with no restart, to the moves child's end).
MOVES_OWED = "moves_owed"
#: The updater state's key for the old copies' cleanup still owed once the moves settled (a version string): an
#: agent switched to the new names keeps its old ids for windows opened before the switch. It gates nothing
#: (`can_move_up` reads MOVES_OWED alone); the service runs the cleanup alone (CLEANUP_ENV) on the moves' backoff.
OLD_COPIES_OWED = "old_copies_owed"
#: Set for the moves child that only removes the old copies (`moves_alone.remove_old_copies`): the service's cleanup
#: tries so far (its backoff's; the child decides from each agent's own count, `moves_alone.UNCHECKED_TRIES`).
CLEANUP_ENV = "PROBE_HOOK_MOVES_CLEANUP"
#: The cleanup's failed window listings in a row an agent stays owed for; at this one it is left to the next update's
#: rename, and doctor says so (`install_move.describe_move`).
CLEANUP_UNCHECKED_TRIES = 3
#: The updater state file's format (its `v`): a file of any other is no record (`load_update_state`).
UPDATE_STATE_VERSION = 1

#: Set in the moves child alone (`open_moves_gate`): its gate is the update guard's verdict it already waited for.
_is_gate_open = False


def load_update_state() -> dict:
    """The updater's saved state, as the service reads it (`StateMixin._load`): its machine folder's file, else
    (none, unreadable or JSON `null` there) the one from before machine folders (plan D8); not a dict or of another
    format (`v`): no record, `{"v": UPDATE_STATE_VERSION}`. Never raises."""
    from probe.foundation.service_api import paths

    data = None
    for path in (paths.update_state_path, lambda: paths.root_dir() / paths.UPDATE_STATE_NAME):
        try:
            data = json.loads(path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data is not None:
            break
    if not isinstance(data, dict) or data.get("v") != UPDATE_STATE_VERSION:
        data = {"v": UPDATE_STATE_VERSION}
    return data


def is_owed(state: object) -> bool:
    """Does updater `state` (its saved dict) owe hook moves? Any version's mark does: a CLI of another version
    (a cycle's newer update child while this one's guard watches, a project venv's `probe`) holds agents too.
    The service replaces or clears another version's mark at its start (`Updater.take_followup`)."""
    if not isinstance(state, dict):
        return False
    mark = state.get(MOVES_OWED)
    return isinstance(mark, str) and bool(mark)


def are_moves_owed() -> bool:
    """Are hook moves still owed, per the updater's state file read as the service reads it? Missing, unreadable,
    malformed or of another format owes none. Never raises."""
    try:
        return is_owed(load_update_state())
    except Exception:  # noqa: BLE001 -- unreadable is no record, as the service reads it
        return False


def can_move_up() -> bool:
    """May this process move an agent past its shim generation now (or install a newer shim)? Not while hook moves
    are owed: the guard may still switch back to a release that serves no newer shim. The moves child passes
    (`open_moves_gate`)."""
    return _is_gate_open or not are_moves_owed()


@contextlib.contextmanager
def open_moves_gate() -> Iterator[None]:
    """The owed moves themselves (`moves_alone.move_hooks`, started only after the guard's verdict): move up."""
    global _is_gate_open
    was, _is_gate_open = _is_gate_open, True
    try:
        yield
    finally:
        _is_gate_open = was


# -- the moves child's answer (`probe.core.run hook_moves`) ----------------------------------------------------------

#: `{"steps": {harness: outcome}}`: each agent's hook step that ran.
STEPS = "steps"
#: Why the child stopped before every move was made: the moves stay owed (`hook_moves.is_done`).
STOPPED = "stopped"
#: `{"skipped": reason}`: nothing ran (a setup held its lock).
SKIPPED = "skipped"
#: `{harness: state}`: each rename onto Probe's new install names that ran.
RENAMES = "renames"
#: `{harness: {"agent": label, "why": MovesWait}}`: agents whose move onto the new names is not finished.
WAITING = "waiting"
#: `{harness: {"agent": label, "why": MovesWait.OLD_WINDOWS}}`: agents switched to the new names (their hooks moved)
#: whose old ids stay only for windows opened before the switch. The moves are done; the cleanup is owed apart.
CLEANUP = "cleanup"
AGENT = "agent"
WHY = "why"


class MovesWait(_StrEnum):
    """Why an agent's move onto Probe's new install names is not finished (C-OLD-INSTALLS D1): doctor's row."""

    #: The guard's verdict for this arrival is not read as done: its rollback target stays.
    GUARD = "guard"
    #: The agent is open, before its switch.
    AGENT_OPEN = "agent_open"
    #: Whether the agent is open could not be checked.
    AGENT_UNCHECKED = "agent_unchecked"
    #: The rename failed before its switch, or backs off after failing (`install_move.run_move`).
    RENAME_FAILED = "rename_failed"
    #: Switched to the new names (its hooks moved); only its old copies' removal waits on the open agent.
    OLD_COPIES = "old_copies"
    #: As OLD_COPIES, but the removal waits only on the agent's chats started before the switch (Claude Code's
    #: windows, Kimi Code's sessions).
    OLD_WINDOWS = "old_windows"
    #: The install record could not be read or written, so the rollback target stays.
    RECORD_UNWRITTEN = "record_unwritten"
    #: Another update or an uninstall holds the install record: no row, the next try goes on.
    INSTALL_BUSY = "install_busy"
