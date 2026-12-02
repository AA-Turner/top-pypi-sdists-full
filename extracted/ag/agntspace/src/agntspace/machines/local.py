"""What a machine remembers about the hub it joined.

- ``<app home>/machine/machine.json`` — the hub's address, its CA (if it
  serves TLS), the name this machine goes by. Nothing secret.
- the machine's token — in the encrypted credential store under
  ``machine:hub`` (Rule 7), never in a file or config.toml.
- ``<app home>/machine/work/`` — where commands run;
  ``<app home>/machine/runners/`` — the GitHub runners it supervises.
"""

from __future__ import annotations

import json
import platform
import socket
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from agntspace.infra.config import app_home

CREDENTIAL_SERVICE = "machine:hub"


def machine_home() -> Path:
    return app_home() / "machine"


def state_path() -> Path:
    return machine_home() / "machine.json"


def work_dir() -> Path:
    return machine_home() / "work"


def runners_dir() -> Path:
    return machine_home() / "runners"


@dataclass
class MachineState:
    hub_url: str
    name: str
    token_id: str = ""
    ca_pem: str = ""
    joined_at: str = ""
    # "https": this machine connects to the hub (join link). "channel": the hub
    # connects to this machine (Nearby join; machines/channel.py), presenting
    # ``hub_cert`` on ``channel_port``. ``install`` answers the hub's locate query.
    transport: str = "https"
    hub_cert: str = ""
    channel_port: int = 0
    install: str = ""


def load_state() -> MachineState | None:
    path = state_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        defaults = {"transport": "https", "channel_port": 0}
        state = MachineState(**{k: data.get(k, defaults.get(k, "")) for k in MachineState.__dataclass_fields__})
        state.channel_port = int(state.channel_port or 0)
        return state
    except (OSError, ValueError, TypeError):
        return None


def save_state(state: MachineState) -> Path:
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(state), indent=2), encoding="utf-8")
    return path


def clear_state() -> None:
    state_path().unlink(missing_ok=True)


def _store() -> Any:
    from agntspace.infra.credentials import CredentialStore  # noqa: PLC0415

    return CredentialStore.default()


def load_token() -> str:
    try:
        rec = _store().get(CREDENTIAL_SERVICE) or {}
    except Exception:  # noqa: BLE001
        return ""
    return str(rec.get("token") or "")


def save_token(token: str) -> None:
    _store().set(CREDENTIAL_SERVICE, {"token": token})


def clear_token() -> None:
    try:
        _store().delete(CREDENTIAL_SERVICE)
    except Exception:  # noqa: BLE001
        pass


def default_name() -> str:
    return socket.gethostname().split(".")[0][:60] or "machine"


def machine_info(name: str, agent_version: str) -> dict[str, Any]:
    """What this machine says about itself when it says hello."""
    system = platform.system().lower()  # linux | darwin | windows
    return {
        "name": name,
        "hostname": socket.gethostname(),
        "platform": system,
        "arch": platform.machine().lower(),
        "os_version": f"{platform.system()} {platform.release()}".strip() + (" (WSL)" if _is_wsl() else ""),
        "agent_version": agent_version,
        "python": sys.version.split()[0],
    }


def wsl_distros() -> dict[str, Any]:
    """The WSL distributions on this Windows computer that can hold a Linux
    runner: ``{"distros": [...], "default": name}``, or ``{}`` when this is not
    Windows, WSL is absent, or the list could not be read. Docker Desktop's
    own distributions are left out (they are not general-purpose Linux)."""
    if not sys.platform.startswith("win"):
        return {}
    import shutil
    import subprocess

    from agntspace.infra.process_flags import no_window_kwargs

    exe = shutil.which("wsl.exe")
    if not exe:
        return {}
    try:
        proc = subprocess.run([exe, "-l", "-v"], capture_output=True, timeout=15, **no_window_kwargs())
    except (OSError, subprocess.SubprocessError):
        return {}
    if proc.returncode != 0:
        return {}
    raw = proc.stdout or b""
    text = raw.decode("utf-16-le", "replace") if b"\x00" in raw[:200] else raw.decode("utf-8", "replace")
    distros: list[str] = []
    default = ""
    for line in text.replace("\x00", "").splitlines()[1:]:
        is_default = line.lstrip().startswith("*")
        parts = line.replace("*", " ").split()
        if not parts:
            continue
        name = parts[0]
        if name.lower().startswith("docker-desktop") or not all(ch.isalnum() or ch in "._-" for ch in name):
            continue
        distros.append(name[:64])
        if is_default:
            default = name[:64]
    return {"distros": distros[:20], "default": default} if distros else {}


def _is_wsl() -> bool:
    if not sys.platform.startswith("linux"):
        return False
    try:
        return "microsoft" in Path("/proc/sys/kernel/osrelease").read_text(encoding="utf-8").lower()
    except OSError:
        return False
