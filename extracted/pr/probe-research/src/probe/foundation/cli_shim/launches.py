"""The program a command asks its shim to start (`probe exec`'s, T42): the shim's own child.

The one thing the shim runs itself, because joining is impossible: the user's program belongs
where they launched `probe exec` (their terminal's process group, cgroup, Slurm allocation, GPUs).
Everything around it (the run, its log, its outputs, its close) stays in the service's command,
which asks over the launcher channel (`probe.sdk.run.launch.program` has the wire) and is told
the program's pid and, later, its exit status.
"""

from __future__ import annotations

import contextlib
import json
import os
import select
import signal
import socket
import subprocess
import time

from probe.foundation.os_backend.ended_child import has_child_ended, load_cgroup
from probe.foundation.service_api.env import SERVICE_OWNED_ENV

#: While the program outlives the service: these reach it from the terminal already (its own
#: process group is the shim's), the rest are passed on.
TERMINAL_SIGNALS = ("SIGINT", "SIGQUIT", "SIGTSTP")
PASSED_ON = ("SIGTERM", "SIGHUP")
#: How often a program waited for alone is looked at between its command's messages, in seconds.
ALONE_POLL_S = 0.2
#: Once that program ended, how long a command that outlived its service gets to record it and end
#: (its channel closes): its last lines print before the shell's prompt. Seconds.
COMMAND_END_WAIT_S = 30.0


class ProgramLauncher:
    """The shim's end of its command's launcher channel: one program at a time."""

    def __init__(self, channel: socket.socket, held: socket.socket) -> None:
        self.channel = channel
        #: Our copy of the command's end while it is in flight (alone there, macOS may collect it):
        #: let go at the command's first message, else a reply to a command gone blocks for good.
        self.held: socket.socket | None = held
        self.program: subprocess.Popen | None = None
        #: The cgroup it died in (`/proc/<pid>/cgroup`), read before it was reaped.
        self._ended_cgroup: str | None = None
        #: A program was started: the command's job ran, whatever happens to it after.
        self.has_launched = False
        self._buffer = b""
        self._fds: list[int] = []
        self.is_open = True

    def receive(self) -> None:
        """What the command sent: a program to start, or a signal for it."""
        try:
            data, fds, _flags, _addr = socket.recv_fds(self.channel, 65536, 2)
        except OSError:
            data, fds = b"", []
        self._fds.extend(fds)
        if not data:
            self.is_open = False
            self._close_fds()
            return
        self._close_held()  # the command wrote this: its end has arrived
        self._buffer += data
        while b"\n" in self._buffer:
            line, self._buffer = self._buffer.split(b"\n", 1)
            with contextlib.suppress(ValueError):
                message = json.loads(line.decode("utf-8"))
                if isinstance(message, dict) and "argv" in message:
                    self._start(message)
                elif isinstance(message, dict) and isinstance(message.get("signal"), int) and self.program:
                    with contextlib.suppress(OSError):
                        self.program.send_signal(message["signal"])

    def wait_alone(self) -> int:
        """The service or the command went away while the program runs (H5, U-D1): wait for it
        here, passing SIGTERM and SIGHUP on. A command that outlived its service (a person's run,
        `commands.PERSON_RUNS`) is still served: its signals, then the exit it records. The
        program's exit status as a shell reports it (128 + N for a signal)."""
        program = self.program
        if program is None:
            return 70
        for name in TERMINAL_SIGNALS:
            with contextlib.suppress(Exception):
                signal.signal(getattr(signal, name), signal.SIG_IGN)
        for name in PASSED_ON:
            with contextlib.suppress(Exception):
                signal.signal(getattr(signal, name), lambda number, _frame: program.send_signal(number))
        while not self._has_ended(program):
            if not self.is_open:
                with contextlib.suppress(subprocess.TimeoutExpired):
                    program.wait(timeout=ALONE_POLL_S)
                continue
            try:
                ready, _, _ = select.select([self.channel], [], [], ALONE_POLL_S)
            except (OSError, ValueError):
                self.is_open = False  # gone: the program alone is waited for
                continue
            if ready:
                self.receive()
        code = program.returncode
        self.report_exit()
        self._wait_for_command_end()
        return 128 - code if code < 0 else code

    def _wait_for_command_end(self) -> None:
        """Until a command still on the channel closes it (it ended), at most COMMAND_END_WAIT_S."""
        deadline = time.monotonic() + COMMAND_END_WAIT_S
        while self.is_open and time.monotonic() < deadline:
            try:
                ready, _, _ = select.select([self.channel], [], [], max(0.0, deadline - time.monotonic()))
            except (OSError, ValueError):
                return
            if ready:
                self.receive()

    def report_exit(self) -> None:
        """The program ended: its status goes to the command, with the cgroup it died in (`OomCounter`)."""
        if self.program is None or not self._has_ended(self.program):
            return
        self._send({"exit": self.program.returncode, "cgroup": self._ended_cgroup})
        self.program = self._ended_cgroup = None

    def _has_ended(self, program: subprocess.Popen) -> bool:
        if program.returncode is None:
            has_ended = has_child_ended(program.pid)
            if has_ended is False:
                return False
            if has_ended:
                self._ended_cgroup = load_cgroup(program.pid)
        return program.poll() is not None

    def _start(self, request: dict) -> None:
        named = request.get("fds") or []
        streams = dict(zip(named, self._fds))
        env = request.get("env")
        if isinstance(env, dict):
            # What the service set on its command (M6) would name that command, not this program.
            env = {name: value for name, value in env.items() if name not in SERVICE_OWNED_ENV}
        try:
            self.program = subprocess.Popen(  # noqa: S603 -- the person's own program, as `probe exec` was given it
                [str(a) for a in request["argv"]], cwd=request.get("cwd") or None,
                env={str(k): str(v) for k, v in env.items()} if isinstance(env, dict) else None,
                stdout=streams.get("stdout"), stderr=streams.get("stderr"),
            )
        except (OSError, ValueError, TypeError) as exc:
            self._send({"error": f"could not run {request['argv'][0]!r}: {exc}"})
        else:
            self.has_launched = True
            self._send({"pid": self.program.pid})
        finally:
            self._close_fds()

    def close(self) -> None:
        """The command ended: the channel goes, with our copy of its end if still held."""
        self.channel.close()
        self._close_held()

    def _close_held(self) -> None:
        if self.held is not None:
            self.held.close()
            self.held = None

    def _send(self, message: dict) -> None:
        with contextlib.suppress(OSError):
            self.channel.sendall(json.dumps(message).encode("utf-8") + b"\n")

    def _close_fds(self) -> None:
        while self._fds:
            with contextlib.suppress(OSError):
                os.close(self._fds.pop())
