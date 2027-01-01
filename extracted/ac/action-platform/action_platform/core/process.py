"""Running a command whose output someone may be following: stdout and stderr merged, every line emitted to the log sink as it arrives, the error excerpt kept."""

from __future__ import annotations

import contextlib
import os
import shutil
import signal
import subprocess
import time
from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from action_platform.runtime.logging import emit

TAIL = 60
EXCERPT = 450
STOP_SECONDS = 10.0


@dataclass
class Completed:
    returncode: int
    output: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


@dataclass(frozen=True)
class Enclosed:
    """A command as this process starts it for it to run isolated: `env` is the starter's own, never the command's."""

    argv: list[str]
    env: dict[str, str] = field(default_factory=dict)


class Isolation(ABC):
    """Where the commands a repository controls run on the hosted platform."""

    @abstractmethod
    def enclose(
        self,
        args: Sequence[str],
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
    ) -> AbstractContextManager[Enclosed]:
        """`args` over a copy of `cwd`, with only what `env` adds to this process's variables; on the way out what the command wrote is under `cwd`. Raises DeployError with the reason when nothing isolated is available."""


ISOLATION: list[Isolation | None] = [None]


def isolate(isolation: Isolation | None) -> None:
    """Make `isolation` the process's: the hosted API and its workers call it once on start; None runs commands as plain children, as on a machine."""
    ISOLATION[0] = isolation


def isolation() -> Isolation | None:
    return ISOLATION[0]


def resolve(args: list[str]) -> list[str]:
    """`args` with the program replaced by its full path from `shutil.which`, so `npm` finds `npm.cmd` on Windows; an unknown program keeps its name."""
    found = shutil.which(args[0]) if args else None

    return [found, *args[1:]] if found else list(args)


def excerpt(lines: list[str], limit: int = EXCERPT) -> str:
    """The error part of a command's output: blank lines dropped, a line repeated by the tool kept once (its last place), then whole lines from the end while they fit in `limit` characters. A single line longer than `limit` is cut at a word with an ellipsis."""
    seen: set[str] = set()
    unique: list[str] = []

    for line in reversed([x.rstrip() for x in lines if x.strip()]):
        if line not in seen:
            seen.add(line)
            unique.append(line)

    kept: list[str] = []
    size = 0

    for line in unique:
        size += len(line) + (1 if kept else 0)

        if size > limit:
            break

        kept.append(line)

    if not kept and unique:
        kept.append(unique[0][: limit - 1].rsplit(" ", 1)[0] + "…")

    return "\n".join(reversed(kept))


def stream(
    args: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    tail: int = TAIL,
) -> Completed:
    """Run `args`, isolated when the process has an isolation."""
    emit("$ " + " ".join(_shown(a) for a in args))
    isolated = isolation()

    if isolated is None:
        return _follow(resolve(args), cwd, env, tail)

    with isolated.enclose(args, cwd, env) as box:
        return _follow(box.argv, None, box.env, tail)


def _follow(
    argv: list[str], cwd: Path | None, env: dict[str, str] | None, tail: int
) -> Completed:
    process = subprocess.Popen(
        argv,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    last: deque[str] = deque(maxlen=tail)

    assert process.stdout is not None

    for line in process.stdout:
        line = line.rstrip("\n")
        last.append(line)
        emit(line)

    process.stdout.close()
    code = process.wait()

    return Completed(code, excerpt(list(last)))


def _shown(arg: str) -> str:
    return arg if len(arg) <= 120 else arg[:117] + "…"


def run_bounded(
    argv: list[str], timeout: float, **options: Any
) -> subprocess.CompletedProcess:
    """`subprocess.run` with its output captured, in a session of its own, so that what runs past `timeout` is stopped with every process it started."""
    with subprocess.Popen(
        argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        **options,
    ) as process:
        try:
            out, err = process.communicate(timeout=timeout)
        except BaseException:
            _stop_tree(process)
            raise

    return subprocess.CompletedProcess(argv, process.returncode, out, err)


def _stop_tree(process: subprocess.Popen) -> None:
    """Ask the process group to end, which lets git remove its lock files, then kill what stays."""
    if os.name != "posix":
        process.kill()

        return

    deadline = time.monotonic() + STOP_SECONDS

    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGTERM)

        while time.monotonic() < deadline:
            process.poll()
            os.killpg(process.pid, 0)
            time.sleep(0.05)

        os.killpg(process.pid, signal.SIGKILL)
