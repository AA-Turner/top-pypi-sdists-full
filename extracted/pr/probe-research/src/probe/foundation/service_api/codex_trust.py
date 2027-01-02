"""The Codex hook-trust answer `python -m probe.core.run codex_trust` gives the Probe service.
Stdlib only: the service's start path and the harness both read it."""

from __future__ import annotations

import enum
import json
import os
from pathlib import Path

#: In a marketplace's folder of Codex's plugin cache: old plugin versions an update holds while it swaps
#: (`codex/open_swap`), and which ones the person switched off while an add switches them on (`codex/switched_off`).
#: Left behind, that update was killed.
HELD_DIRNAME = ".probe-held"
#: In Probe's state folder: the Codex plugin update that waits (`codex/live.PluginWait`).
WAIT_RECORD_NAME = "codex-plugin-wait.json"
#: Where releases before the files in HELD_DIRNAME kept the plugins to switch off again (`codex/switched_off`).
OLD_SWITCHED_OFF_NAME = "codex-switched-off.json"
#: In Probe's state folder: every Codex home that ever had a HELD_DIRNAME, one JSON string per line.
HELD_HOMES_NAME = "codex-held-homes"


def save_held_home(state_dir: Path, home: Path) -> None:
    """Before anything is held in the Codex at `home`: only one terminal may name it (`CODEX_HOME`), and the service
    must find it if that is killed. Raises OSError."""
    if home in load_held_homes(state_dir):
        return
    state_dir.mkdir(parents=True, exist_ok=True)
    with open(state_dir / HELD_HOMES_NAME, "a", encoding="utf-8") as handle:
        handle.write(f"\n{json.dumps(str(home))}\n")  # on a line of its own, after one a kill cut short too


def load_held_homes(state_dir: Path) -> list[Path]:
    """Every home `save_held_home` saved. Never raises."""
    try:
        lines = (state_dir / HELD_HOMES_NAME).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return []
    homes = []
    for line in filter(None, lines):
        try:
            home = json.loads(line)
        except ValueError:
            continue
        if isinstance(home, str) and home:
            homes.append(Path(home))
    return homes


def is_maybe_there(path: "str | os.PathLike[str]") -> bool:
    """Is something at `path`, a link itself included? Yes too when that cannot be told: only what is surely gone
    leaves nothing to finish."""
    try:
        os.lstat(path)
        return True
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True


class Trust:
    """`codex/hooks.heal`'s `outcome`, which the Probe service's healer (`probe.service.hooks.codex_trust`) reads."""

    #: Codex trusts every hook `approve` may approve (`approved`: those it
    #: approved just now; none when none waited).
    SETTLED = "settled"
    #: Some still waits: Codex refused the write, did not confirm it, or a hook
    #: stayed untrusted (`error` says which).
    WAITING = "waiting"
    #: Codex is installed but did not answer.
    UNASKED = "unasked"
    #: No codex on this PATH: nothing to ask.
    NO_CODEX = "no_codex"


class TrustReason(str, enum.Enum):  # noqa: UP042 -- not compat's StrEnum: the service's start path is stdlib only
    """Why the last ask did not settle (`heal`'s `reason`): a fixed slug for `service.state`, never free text."""

    __str__ = str.__str__
    __format__ = str.__format__

    #: The Probe service did not answer `hooks.ready`, or its answer could not be read.
    SERVICE_UNANSWERED = "service_unanswered"
    #: The Probe service says it cannot run Codex's hooks.
    SERVICE_NOT_READY = "service_not_ready"
    #: `codex plugin add probe-hooks@<marketplace>` failed.
    PLUGIN_ADD_FAILED = "plugin_add_failed"
    #: Codex could not list its hooks.
    HOOKS_UNLISTED = "hooks_unlisted"
    #: The shim's hooks are not all trusted after the approval.
    SHIM_UNTRUSTED = "shim_untrusted"
    #: The old plugins' hooks could not be switched off.
    YIELD_FAILED = "yield_failed"
    #: The shim move raised.
    MOVE_CRASHED = "move_crashed"
    #: Codex refused, did not confirm, or left some of Probe's hooks unapproved.
    APPROVE_FAILED = "approve_failed"
    #: No Codex here answered the approval.
    CODEX_UNANSWERED = "codex_unanswered"
    #: The healer's child did not start, outlived its wait, or wrote no readable answer.
    CHILD_UNANSWERED = "child_unanswered"
    #: The newer shim's installed copy is not its frozen bytes, and Codex could not be put back on gen 1.
    SHIM_CHANGED = "shim_changed"
