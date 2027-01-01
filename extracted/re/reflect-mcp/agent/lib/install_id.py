# @scry.entry
# id: code.install-id~15d352f6
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:install-id"
#   - "install-id"
#   - "topic:code-instance-split"
#   - "code-instance-split"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   The id of one install and the id of the machine that runs it. An
#   install id (`rfx-` and 8 hex) lives in the instance, in
#   agent/runtime/state/install.yaml (tracked in git, so it moves with the
#   instance), with the machine that last claimed it, its lineage and its
#   moves. A machine id (`m-` and 8 hex) lives in
#   ~/.config/reflect/machine.json. When the two differ the instance was
#   copied or moved and `claim` says which: move keeps the id, fork mints a
#   new one. Also: install.yaml, machine.json, rfx, copied instance, move
#   or fork, lineage, CS14, code split, hostname change.
# rationale: >
#   Wake records from two installs must be told apart, and a second copy of
#   an instance must not write under the first one's name.
# applies: >
#   reading or writing the install id, stamping a wake or report with it,
#   qualifying a wake id across installs, moving an instance to another
#   machine, changing what counts as a new machine
# seeded_questions:
#   - "Where is reflect's install id stored?"
#   - "How does reflect notice a copied machine?"
#   - "install.yaml machine.json move fork lineage"
# @scry.entry.end
"""The install id and the machine id (design.reflect-code-instance-split,
section 18.1).

``install.yaml`` is in the instance and travels with it.  ``machine.json``
is in this user's ``~/.config/reflect`` and does not.  Comparing the machine
id written in the first with the one in the second says whether the instance
is running where it was last claimed.

What a mismatch does is in ``agent.runtime.lib.install_hold``.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import socket
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import yaml

INSTALL_REL = Path("agent/runtime/state/install.yaml")

# The four answers of ``state()``.
NONE = "none"          # no install.yaml: nothing to compare
MATCH = "match"
MISMATCH = "mismatch"
UNKNOWN = "unknown"    # a file exists and cannot be read

_INSTALL_ID_RE = re.compile(r"^rfx-[0-9a-f]{8}$")
_MACHINE_ID_RE = re.compile(r"^m-[0-9a-f]{8}$")


class InstallError(RuntimeError):
    """A file cannot be read, or a claim cannot be made."""


@dataclass(frozen=True)
class State:
    status: str
    install_id: str | None = None
    claimed_by: str | None = None     # machine id in install.yaml
    machine: str | None = None        # machine id of this machine
    detail: str = ""


def install_file(root: Path) -> Path:
    return Path(root) / INSTALL_REL


def machine_file() -> Path:
    """Beside the instance pointer file, under this user's home."""
    return Path.home() / ".config" / "reflect" / "machine.json"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _put(path: Path, text: str, *, only_new: bool) -> bool:
    """Write the whole file at once.  With ``only_new`` an existing file is
    kept and False returned, so the first of two writers wins."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        if only_new:
            try:
                os.link(tmp, path)
            except FileExistsError:
                return False
        else:
            os.replace(tmp, path)
        return True
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


# ── the machine ──────────────────────────────────────────────────────────────

def read_machine() -> dict | None:
    """machine.json, or None when there is none."""
    try:
        path = machine_file()
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RuntimeError) as exc:
        raise InstallError(f"cannot read the machine id file: {exc}") from exc
    if not isinstance(data, dict) or not _MACHINE_ID_RE.match(str(data.get("machine_id"))):
        raise InstallError(f"{path} holds no machine id")
    return data


def machine_id() -> str:
    """This machine's id, made the first time it is asked for.  It is random,
    not a hostname or a hardware id: those change on a rename or a reinstall."""
    data = read_machine()
    if data is None:
        fresh = {"machine_id": f"m-{secrets.token_hex(4)}", "created_at": _now(),
                 "hostname": socket.gethostname()}
        try:
            _put(machine_file(), json.dumps(fresh) + "\n", only_new=True)
        except (OSError, RuntimeError) as exc:
            raise InstallError(f"cannot write the machine id file: {exc}") from exc
        data = read_machine()
        if data is None:
            raise InstallError("the machine id file vanished after it was written")
    return data["machine_id"]


def renamed_from() -> str | None:
    """The hostname machine.json holds, when this machine now has another."""
    try:
        data = read_machine()
    except InstallError:
        return None
    was = str((data or {}).get("hostname") or "")
    return was if was and was != socket.gethostname() else None


def _note_hostname() -> None:
    data = read_machine()
    if data is not None and renamed_from():
        data["hostname"] = socket.gethostname()
        _put(machine_file(), json.dumps(data) + "\n", only_new=False)


# ── the instance ─────────────────────────────────────────────────────────────

def read_install(root: Path) -> dict | None:
    """install.yaml, or None when the instance has none."""
    path = install_file(root)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise InstallError(f"cannot read {path}: {exc}") from exc
    if (not isinstance(data, dict)
            or not _INSTALL_ID_RE.match(str(data.get("install_id")))
            or not _MACHINE_ID_RE.match(str(data.get("machine_id")))):
        raise InstallError(f"{path} holds no install id and machine id")
    return data


def _dump(data: dict) -> str:
    return yaml.safe_dump(data, sort_keys=False, default_flow_style=False)


def _new_record(machine: str, *, reason: str, parent: str | None,
                lineage: list, moves: list) -> dict:
    new_id, now = f"rfx-{secrets.token_hex(4)}", _now()
    row = {"id": new_id, "from": now, "reason": reason, "parent": parent}
    return {"install_id": new_id, "machine_id": machine, "claimed_at": now,
            "lineage": [*lineage, row], "moves": moves}


def mint(root: Path) -> tuple[dict, bool]:
    """Give the instance an id.  ``(record, made)``; an instance that has one
    keeps it."""
    found = read_install(root)
    if found is not None:
        return found, False
    data = _new_record(machine_id(), reason="init", parent=None, lineage=[], moves=[])
    made = _put(install_file(root), _dump(data), only_new=True)
    return (data, True) if made else (read_install(root), False)


def state(root: Path) -> State:
    """Whether the instance is on the machine that claimed it.  An instance
    with no install.yaml reads nothing else, and writes nothing."""
    try:
        data = read_install(root)
        if data is None:
            return State(NONE)
        here = machine_id()
    except InstallError as exc:
        return State(UNKNOWN, detail=str(exc))
    status = MATCH if data["machine_id"] == here else MISMATCH
    return State(status, data["install_id"], data["machine_id"], here)


def claim(root: Path, mode: str) -> dict:
    """``move``: the same install on a new machine; the id stays.
    ``fork``: a second install made from a copy; a new id, whose lineage row
    names the old one as parent.  Returns the record now in the file."""
    if mode not in ("move", "fork"):
        raise InstallError(f"claim takes move or fork, not {mode!r}")
    data = read_install(root)
    if data is None:
        raise InstallError("this instance has no install id; run `reflect install init`")
    here = machine_id()
    if mode == "move":
        if data["machine_id"] == here:
            _note_hostname()
            return data
        now = _now()
        data = {**data, "machine_id": here, "claimed_at": now,
                "moves": [*(data.get("moves") or []),
                          {"at": now, "from_machine": data["machine_id"],
                           "to_machine": here}]}
    else:
        data = _new_record(here, reason="fork", parent=data["install_id"],
                           lineage=data.get("lineage") or [],
                           moves=data.get("moves") or [])
    _put(install_file(root), _dump(data), only_new=False)
    _note_hostname()
    return data
