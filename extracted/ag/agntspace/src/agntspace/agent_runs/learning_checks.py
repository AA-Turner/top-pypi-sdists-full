"""Fixed local checks. The server never supplies commands or shell arguments."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

PROFILES = ("paths", "pytest", "ruff", "architecture")


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE, timeout=60).stdout


def index_snapshot() -> tuple[str, list[str]]:
    tree = git("write-tree").decode().strip()
    raw = git("diff", "--cached", "--no-renames", "--name-only", "--diff-filter=AM", "-z")
    if git("write-tree").decode().strip() != tree:
        raise ValueError("The Git index changed. Retry the check.")
    return tree, [name.decode("utf-8") for name in raw.split(b"\0") if name]


def execute(profiles: set[str], tree: str) -> dict[str, str]:
    """Run only after local consent, against an isolated copy of the exact staged tree."""
    if not profiles <= set(PROFILES[1:]):
        raise ValueError("Unsupported check profile")
    if not profiles:
        return {}
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    venv = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python = str(venv) if venv.is_file() else sys.executable
    commands = {
        "pytest": [python, "-m", "pytest", "-q"],
        "architecture": [python, "-m", "pytest", "-q", "tests/arch"],
        "ruff": [python, "-m", "ruff", "check", "."],
    }
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHONPATH", "PYTEST_"))
    }
    results = {}
    for profile in sorted(profiles):
        with tempfile.TemporaryDirectory(prefix="agntspace-check-") as directory:
            dest = Path(directory)
            git("-C", str(root), "checkout-index", "--all", "--prefix=" + dest.as_posix() + "/")
            if git("write-tree").decode().strip() != tree:
                raise ValueError("The Git index changed. Retry the check.")
            env["PYTHONPATH"] = os.pathsep.join(str(dest / sub) for sub in ("server/src", "src"))
            try:
                code = subprocess.run(
                    commands[profile],
                    cwd=directory,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    timeout=300,
                    check=False,
                ).returncode
                results[profile] = {0: "passed", 1: "failed"}.get(code, "unavailable")
            except (OSError, subprocess.TimeoutExpired):
                results[profile] = "unavailable"
    return results
