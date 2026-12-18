"""A key this computer holds that belongs to another computer: the server's 401 `credential_wrong_machine` (F1 D19,
R34), and the line that tells a person to sign in here, said once per (key, computer) (D24)."""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

#: The 401's `code` (the server's `MessageCode.CREDENTIAL_WRONG_MACHINE`, F1 PR1) and its `message_id`.
WRONG_MACHINE_CODE = "credential_wrong_machine"
WRONG_MACHINE_MESSAGE_ID = "wrong_machine"
#: Key fingerprints one computer's note keeps (the oldest go first).
_MAX_TOLD = 16

#: This process's refused keys by fingerprint: the SDK's stale-credential line reads it (`get_refused_key`).
_refused: dict[str, OtherMachineKey] = {}


@dataclass(frozen=True)
class OtherMachineKey:
    """A key the server refused because it belongs to another computer, and that computer as the server named it."""

    key_fingerprint: str
    machine_name: str = ""
    machine_id_prefix: str = ""

    def describe_sign_in_here(self) -> str:
        """The D24 line: what to run on this computer."""
        named = f"belongs to {self.machine_name}" if self.machine_name else "belongs to another computer"
        prefix = f", id starts {self.machine_id_prefix}" if self.machine_id_prefix else ""
        return (f"Probe: this computer is not signed in (the saved key {named}{prefix}). Run `probe login` here; "
                "with no browser it prints a link to approve from any computer. Batch jobs: `probe exec --job-token`.")


def get_key_fingerprint(token: str) -> str:
    """The fingerprint a note and the process memory keep of `token` (never the key)."""
    from .machine_key import get_token_fingerprint

    return get_token_fingerprint(token.strip())


def read_other_machine_key(status: int | None, body: object, token: str | None) -> OtherMachineKey | None:
    """The refusal in an error answer's parsed JSON `body` (flat, R34; a nested `detail` object read too), else
    None. `token` is the key the request carried."""
    if status != 401 or not isinstance(body, Mapping):
        return None
    fields: dict[str, Any] = dict(body)
    if isinstance(body.get("detail"), Mapping):
        fields.update(body["detail"])
    if fields.get("code") != WRONG_MACHINE_CODE:
        return None
    return OtherMachineKey(
        get_key_fingerprint(token) if token else "",
        machine_name=_get_short_text(fields.get("machine_name"), 64),
        machine_id_prefix=_get_short_text(fields.get("machine_id_prefix"), 16),
    )


def load_other_machine_key(name: str | None = None) -> OtherMachineKey | None:
    """The saved key when it is another computer's and this one holds none of its own (D22, D24), else None."""
    from probe.foundation.machine_slot import TOKEN_DEVICE_KEY, KeyPlace, find_key_place

    from .settings import get_this_device_id, load_raw_context

    context = load_raw_context(name)
    token = context.get("token")
    if not isinstance(token, str) or not token.strip():
        return None
    if find_key_place(context, get_this_device_id()) is not KeyPlace.NONE:
        return None
    return OtherMachineKey(get_key_fingerprint(token), machine_id_prefix=str(context.get(TOKEN_DEVICE_KEY) or "")[:8])


def save_refused_key(refused: OtherMachineKey) -> None:
    """Remember for this process that the server refused this key as another computer's."""
    if refused.key_fingerprint:
        _refused[refused.key_fingerprint] = refused


def get_refused_key(token: str | None) -> OtherMachineKey | None:
    """The refusal this process saw for `token`, if the server said it belongs to another computer."""
    return _refused.get(get_key_fingerprint(token)) if token else None


def print_sign_in_here_once(refused: OtherMachineKey | None, stream: TextIO | None = None) -> bool:
    """Print the D24 line on `stream` (stderr) unless this computer already said it for this key (None: no
    refusal, nothing to say). Remembered beside this computer's device file, one note per machine id, so on a
    shared home each computer keeps its own. True when printed. Never raises."""
    if refused is None:
        return False
    try:
        path = _get_note_path()
        told = _load_told(path)
        if refused.key_fingerprint and refused.key_fingerprint in told:
            return False
        print(refused.describe_sign_in_here(), file=sys.stderr if stream is None else stream)
        if refused.key_fingerprint:
            _save_told(path, [*told, refused.key_fingerprint][-_MAX_TOLD:])
        return True
    except Exception:  # noqa: BLE001 -- a hint; the refusal itself is already said
        return False


def _get_note_path() -> Path:
    from .device_identity import device_file, read_device_instance_id

    machine = read_device_instance_id() or "none"
    digest = hashlib.sha256(machine.encode("utf-8")).hexdigest()[:12]
    return device_file().parent / f"sign-in-told-{digest}.json"


def _load_told(path: Path) -> list[str]:
    # Read as the device file is (`device_identity._read`: no FIFO, no symlink, bounded): a shared home's state
    # folder is writable by others, and a FIFO here would hang every refused command.
    from .device_identity import _read

    data = _read(path)
    told = data.get("told") if isinstance(data, dict) else None
    return [item for item in told if isinstance(item, str)] if isinstance(told, list) else []


def _save_told(path: Path, told: list[str]) -> None:
    from probe.foundation.durable.durable import write_json_atomic

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(path, {"told": told}, indent=None, mode=0o600)
    except OSError:
        pass


def _get_short_text(value: object, limit: int) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""
