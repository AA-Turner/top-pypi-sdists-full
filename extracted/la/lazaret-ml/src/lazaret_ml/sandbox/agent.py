"""The remote sandbox's agent, run on a rented machine next to Docker and gVisor.

The host (:mod:`lazaret_ml.sandbox.remote`) sends one JSON request per call on stdin.
The agent runs it with an ordinary :class:`~lazaret_ml.sandbox.docker.DockerSandbox` on
that machine, so the containers, the egress proxy and the gVisor monitor are exactly the
local ones, and prints one line: :data:`MARKER` and a JSON reply.

The machine holds no secrets, so neither does the agent. It runs as root, because it
drives Docker and listens on the monitor socket; untrusted files are only ever opened
inside the containers, as on a local sandbox.

A reply to a writable task also lists the quarantine's regular files, with sizes and
SHA-256 hashes, so the host can fetch what changed and check every byte it receives.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import shutil
import stat
import sys
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import Any

from lazaret_ml.config import SandboxConfig
from lazaret_ml.sandbox.docker import (
    NOBODY,
    DockerSandbox,
    ProgramOutput,
    Sandbox,
    SandboxSetupError,
    TaskOutput,
)
from lazaret_ml.sandbox.monitor import Event, MonitorReport

MARKER = "LAZARET_AGENT "
CHUNK = 1 << 20


# -- wire format -------------------------------------------------------------------


def encode_task(output: TaskOutput) -> dict[str, Any]:
    return dataclasses.asdict(output)


def encode_program(output: ProgramOutput) -> dict[str, Any]:
    return dataclasses.asdict(output)


def _monitor(raw: Any) -> MonitorReport | None:  # noqa: ANN401
    if not isinstance(raw, dict):
        return None
    return MonitorReport(
        events=[Event(**event) for event in raw.get("events", [])],
        dropped=int(raw.get("dropped", 0)),
        errors=[str(e) for e in raw.get("errors", [])],
        connections=int(raw.get("connections", 0)),
        repeats=int(raw.get("repeats", 0)),
    )


def decode_task(raw: dict[str, Any]) -> TaskOutput:
    return TaskOutput(
        result=raw.get("result"),
        error=raw.get("error"),
        proxy_log=list(raw.get("proxy_log", [])),
        monitor=_monitor(raw.get("monitor")),
        container_id=str(raw.get("container_id", "")),
        proxy_address=raw.get("proxy_address"),
    )


def decode_program(raw: dict[str, Any]) -> ProgramOutput:
    return ProgramOutput(
        exit_code=raw.get("exit_code"),
        stdout=str(raw.get("stdout", "")),
        stderr=str(raw.get("stderr", "")),
        error=raw.get("error"),
        monitor=_monitor(raw.get("monitor")),
        container_id=str(raw.get("container_id", "")),
    )


def safe_name(name: str) -> str:
    """A quarantine-relative POSIX path, or SandboxSetupError."""
    path = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or "\0" in name
        or path.is_absolute()
        or any(part in ("", ".", "..") for part in path.parts)
        or path.as_posix() != name
    ):
        raise SandboxSetupError(f"unsafe file name from the remote sandbox: {name[:200]!r}")
    return name


# -- the quarantine on this machine ---------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def listing(quarantine: Path) -> dict[str, list[Any]]:
    """Every regular file: relative name -> [size, sha256]. Links are left out.

    Hashes are cached by size and modification time, next to the quarantine, so a
    large download is hashed once.
    """
    cache_file = quarantine.with_name(quarantine.name + ".hashes.json")
    try:
        cache = json.loads(cache_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    found: dict[str, list[Any]] = {}
    fresh: dict[str, list[Any]] = {}
    for root, dirs, names in os.walk(quarantine):
        dirs.sort()
        for name in sorted(names):
            path = Path(root) / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                continue
            rel = path.relative_to(quarantine).as_posix()
            key = [info.st_size, info.st_mtime_ns]
            cached = cache.get(rel)
            sha = cached[2] if isinstance(cached, list) and cached[:2] == key else None
            sha = sha or sha256_file(path)
            fresh[rel] = [*key, sha]
            found[rel] = [info.st_size, sha]
    cache_file.write_text(json.dumps(fresh), encoding="utf-8")
    return found


def prepare(quarantine: Path, remove: list[str]) -> None:
    """Remove files the host no longer has, and hand the tree to the sandbox user."""
    quarantine.mkdir(parents=True, exist_ok=True)
    for name in remove:
        target = quarantine / safe_name(name)
        if target.is_symlink() or target.is_file():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)
    # Run as root, DockerSandbox runs containers as nobody: give it the files.
    lchown = getattr(os, "lchown", None)
    geteuid = getattr(os, "geteuid", None)
    if lchown is None or geteuid is None or geteuid() != 0:
        return
    for root, dirs, names in os.walk(quarantine):
        for name in [*dirs, *names]:
            lchown(Path(root) / name, NOBODY, NOBODY)
    lchown(quarantine, NOBODY, NOBODY)


def ensure_image(sandbox: DockerSandbox) -> str:
    """Describe the sandbox, pulling a pinned image the first time."""
    try:
        return sandbox.describe()
    except SandboxSetupError:
        if "@sha256:" not in sandbox.image:
            raise
        sandbox.pull_image()
        return sandbox.describe()


# -- requests ---------------------------------------------------------------------------


def handle(
    request: dict[str, Any], make: Callable[[SandboxConfig], Sandbox] = DockerSandbox
) -> dict[str, Any]:
    config = SandboxConfig(**request["config"])
    sandbox = make(config)
    op = request.get("op")
    if op == "describe":
        if isinstance(sandbox, DockerSandbox):
            return {"description": ensure_image(sandbox)}
        return {"description": sandbox.describe()}
    quarantine = Path(request["quarantine"])
    prepare(quarantine, [str(name) for name in request.get("remove", [])])
    if op == "task":
        read_only = bool(request.get("read_only", False))
        writable = request.get("writable")
        task = sandbox.run_task(
            request["job"],
            quarantine,
            bool(request["egress"]),
            read_only=read_only,
            writable=str(writable) if writable is not None else None,
        )
        reply: dict[str, Any] = {"output": encode_task(task)}
        if not read_only or writable is not None:
            reply["files"] = listing(quarantine)
        return reply
    if op == "program":
        program = sandbox.run_program(
            list(request["command"]),
            quarantine,
            env=request.get("env") or {},
            tmpfs_mb=int(request.get("tmpfs_mb", 1024)),
        )
        return {"output": encode_program(program)}
    raise SandboxSetupError(f"unknown request: {op!r}")


def main() -> int:
    try:
        reply = handle(json.loads(sys.stdin.read()))
    except SandboxSetupError as exc:
        reply = {"setup_error": str(exc)}
    except Exception as exc:
        reply = {"setup_error": f"the remote agent failed: {type(exc).__name__}: {exc}"[:500]}
    sys.stdout.write(MARKER + json.dumps(reply) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
