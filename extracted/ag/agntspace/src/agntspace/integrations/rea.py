"""Fixed local Windows REA distribution. No executable, URL or directory from HTTP."""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path


def _programs() -> Path | None:
    local = os.environ.get("LOCALAPPDATA")
    if sys.platform != "win32" or not local or not Path(local).is_absolute():
        return None
    return Path(local) / "Programs" / "REA"


def _one(root: Path | None, pattern: str) -> Path | None:
    # Do not silently switch between installs if an upgrade left two copies.
    matches = list(root.glob(pattern)) if root and root.is_dir() else []
    return matches[0] if len(matches) == 1 and matches[0].is_file() else None


def _listening() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 8425), timeout=0.3):
            return True
    except OSError:
        return False


def _inputs() -> Path:
    return Path.home() / "REA" / "Inputs"


def _files() -> dict[str, Path]:
    folder = _inputs()
    if not folder.is_dir() or folder.resolve() != folder:
        return {}
    files = {}
    for path in folder.iterdir():
        if path.suffix.lower() not in {".exe", ".dll", ".jdb2"}:
            continue
        try:
            if (
                not path.is_symlink()
                and path.is_file()
                and path.resolve() == path
                and path.stat().st_nlink == 1
            ):
                files[path.name] = path
        except FileNotFoundError:
            continue  # Explorer moved a file during the scan.
    return files


def show_folder() -> dict:
    folder = _inputs()
    if not _programs() or folder.resolve() != folder:
        raise ReaError("input_missing")
    folder.mkdir(parents=True, exist_ok=True)
    os.startfile(folder)  # type: ignore[attr-defined]  # Windows only
    return {"opened": True}


def _runtime() -> tuple[Path | None, Path | None, str | None]:
    root = _programs()
    node = _one(root, "node-v*-win-x64/node.exe")
    cli = _one(root, "rea-*/node_modules/rea-agents/scripts/rea.mjs")
    version = re.fullmatch(r"rea-(\d+\.\d+\.\d+)", cli.parents[3].name) if cli else None
    return node, cli, version[1] if node and version else None


def _desktop() -> tuple[Path | None, Path | None]:
    root = _programs()
    return _one(root, "jdk-*/bin/javaw.exe"), _one(root, "jeb-ce-*/bin/app/jebi.jar")


def status() -> dict:
    _, _, version = _runtime()
    return {
        "windows": sys.platform == "win32",
        "version": version,
        "launcher": all(_desktop()),
        "listening": _listening() if _programs() else False,
        "inputs": sorted(_files(), key=str.casefold) if version else [],
    }


class ReaError(Exception):
    """Only these short local error keys are exposed to the UI."""


def _environment() -> dict[str, str]:
    # Do not pass keys, node injection options or a configured remote provider.
    keep = {
        "SYSTEMROOT",
        "WINDIR",
        "COMSPEC",
        "TEMP",
        "TMP",
        "PATH",
        "PATHEXT",
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "PROGRAMDATA",
        "PROGRAMFILES",
        "SYSTEMDRIVE",
        "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS",
    }
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    env["REA_JEB_MCP_URL"] = "http://127.0.0.1:8425/mcp"
    return env


def _call(*args: str) -> dict:
    node, cli, version = _runtime()
    if not node or not cli or not version:
        raise ReaError("missing")
    try:
        process = subprocess.run(
            [str(node), str(cli), *args, "--json"],
            cwd=cli.parents[3],
            env=_environment(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise ReaError("timeout") from exc
    if process.returncode:
        raise ReaError("command_failed")
    data = json.loads(process.stdout)
    if not isinstance(data, dict):
        raise ReaError("invalid_reply")
    return data


def check() -> dict:
    report = _call("mcp", "doctor")
    tools = report["inventory"]["tools"]
    observed, expected = tools["observed"], tools["expected"]
    if report["server"]["name"] != "rea" or type(observed) is not int or type(expected) is not int:
        raise ReaError("invalid_reply")
    return {
        "version": report["server"]["version"],
        "observed": observed,
        "expected": expected,
        "healthy": report["healthy"] is True and observed == expected and expected > 0,
    }


def launch() -> dict:
    java, launcher = _desktop()
    if not java or not launcher:
        raise ReaError("missing")
    subprocess.Popen(
        [str(java), "-jar", str(launcher), "--start-client", "--"],
        cwd=launcher.parents[2],
        env=_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return {"started": True}


def _jeb(*args: str) -> dict:
    if not _listening():
        raise ReaError("offline")
    result = _call(*args)["normalized_result"]
    if result["engine"]["name"] != "jeb":
        raise ReaError("invalid_reply")
    return result


def inspect() -> dict:
    return {"version": _jeb("inspect-jeb-client")["engine"]["version"]}


def open_project(filename: str) -> dict:
    # Lookup by exact entry, never join an untrusted path to the directory.
    path = _files().get(filename)
    if path is None:
        raise ReaError("input_missing")
    result = _jeb("open-jeb-project", str(path))
    return {"project": result["project_name"] or filename}


def units(index: int) -> dict:
    page = _jeb("list-jeb-units", "--index", str(index), "--count", "100")
    return {
        "units": [{"unit_path": u["unit_path"], "unit_type": u["unit_type"]} for u in page["units"]]
    }


def decompile(unit: str, item: str, kind: str) -> dict:
    result = _jeb("decompile-jeb-item", item, kind, "--unit-path", unit)
    return {"text": result["text"]}
