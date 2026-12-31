"""Did a person type this command at a shell's prompt? Asked of what started it: the streams can't say, as a person's
`probe ... | jq` and a script's both have a pipe for stdout."""

from __future__ import annotations

import os
import re
import signal
import stat
import struct
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.caller.caller import Caller
from probe.foundation.service_api import procid

#: How far up to look: past a few wrappers and subshells, the shell is there or it isn't.
_MAX_STEPS = 16
#: Programs that run the command they are given, once and as given, and stay above it (`env` and `nohup` become it). Any
#: other program that ran it chose to: `xargs`, `find` and `watch` may have the whole command in their own too.
_WRAPPERS = {"uv", "uvx", "timeout", "gtimeout", "time", "gtime", "sudo", "doas", "caffeinate", "flock", "strace",
             "op", "doppler", "infisical"}
_KSH = {"ksh", "ksh93"}
#: A shell's options that take the next word (`--rcfile FILE`, `-o vi`, fish's `-C COMMAND`), the one that reads
#: commands from stdin whatever follows (`bash -s -- NAME`), and those that give it a command.
_OPTION_WITH_VALUE = re.compile(r"--(rcfile|init-file|init-command)|-C|[-+][A-Za-z]*[oO]")
_STDIN_OPTION = re.compile(r"-[A-Za-z]*s[A-Za-z]*")
_COMMAND_OPTION = re.compile(r"-[A-Za-z]*c[A-Za-z]*|--command(=.*)?")
#: Linux `PF_FORKNOEXEC` and macOS `P_EXEC`: whether a process ran a program since its fork.
_FORKED_FLAG, _EXECUTED_FLAG = 0x40, 0x4000
#: macOS `struct kinfo_proc` (`<sys/sysctl.h>`): its size, and where its fields are.
_KINFO_SIZE, _FLAGS_AT, _IGNORED_AT, _NAME_AT, _PARENT_AT, _GROUP_AT, _TERMINAL_AT = 648, 32, 232, 243, 560, 564, 572
_NAME_SIZE = 17
#: `PROC_PIDLISTFDS`, `PROX_FDTYPE_VNODE`, `PROC_PIDFDVNODEINFO`.
_LIST_FILES, _VNODE, _READ_VNODE = 1, 1, 1
#: `CTL_KERN`, `KERN_PROC`, `KERN_PROC_PID`.
_KINFO_NAME = (1, 14, 1)


@dataclass(frozen=True)
class _Process:
    pid: int
    parent: int
    group: int
    has_terminal: bool
    #: The signals it ignores: bit n - 1 for signal n.
    ignored: int
    name: str
    args: tuple[str, ...]
    #: It has run no program since its parent made it.
    is_fork: bool

    def is_copy_of(self, other: _Process | None) -> bool:
        """A subshell: a fork under the same name (busybox runs its `xargs` in one, under that name) that opened no file
        of its own (bash runs a script with no `#!` in one, and reads it)."""
        if other is None or not self.is_fork or self.name != other.name:
            return False
        mine, theirs = _read_files(self.pid), _read_files(other.pid)
        return mine is not None and theirs is not None and all(
            theirs.get(number) == file for number, file in mine.items() if number > 2 and stat.S_ISREG(file[0]))

    def is_ignoring(self, number: int) -> bool:
        return bool(self.ignored >> (number - 1) & 1)


def is_typed_at_prompt(words: Sequence[str]) -> bool:
    """Did an interactive shell start this command (`words`: what follows `probe`)? What only passes it on (`uv run`,
    `env`, `timeout`) and the shell's own copies (a subshell) are looked past. A script, `xargs`, `make` or any other
    program that ran it is a no, and so is what can't be read. Never raises."""
    words = tuple(words)
    try:
        command = _read(Caller.get_current().pid)
        if command is None or not command.has_terminal:
            return False
        found = _read(command.parent)
        for _ in range(_MAX_STEPS):
            if found is None:
                return False
            if _is_prompt(found, command):
                return True
            above = _read(found.parent)
            if not (_is_passing_on(found, words) or found.is_copy_of(above)):
                return False
            found = above
    except Exception:  # noqa: BLE001 -- who typed it never costs a command
        pass
    return False


def _is_prompt(shell: _Process, command: _Process) -> bool:
    """A shell at its prompt leads a group on a terminal and ignores SIGTTOU: without that, taking the terminal back from
    a job would stop it. `timeout` does too, but in one group with what it runs; a shell shares its group only with a
    `$(...)`, and ignores SIGTSTP as well (ksh does not). A fork is never one (ksh runs a script with no `#!` so)."""
    return (not shell.is_fork and shell.has_terminal and shell.pid == shell.group and shell.is_ignoring(signal.SIGTTOU)
            and (shell.group != command.group or shell.is_ignoring(signal.SIGTSTP) or shell.name in _KSH)
            and _is_reading_terminal(shell))


def _is_reading_terminal(shell: _Process) -> bool:
    """`bash -i` does all that for a script, a `-c` command and a file on its stdin too: nobody typed those."""
    at = 1 if os.path.basename(shell.args[0]) != "busybox" else 2  # `busybox ash`
    words = shell.args[at:]
    for before, word in zip(("", *words), words):
        if _COMMAND_OPTION.fullmatch(word):
            return False
        if _STDIN_OPTION.fullmatch(word):
            break
        if not word.startswith(("-", "+")) and not _OPTION_WITH_VALUE.fullmatch(before):
            return False
    files = _read_files(shell.pid) or {}
    terminals = {number for number, file in files.items() if number not in (1, 2) and stat.S_ISCHR(file[0])}
    # `while read ...; done < list` puts the list on the prompt's own stdin, and the terminal aside meanwhile: beside the
    # one a shell holds for job control (255 in bash, none in ksh, 10 in others), all that `bash -i < script` has.
    for_jobs = set() if shell.name in _KSH else {255} if 255 in terminals else {10}
    return 0 in terminals or bool(terminals - for_jobs)


def _is_passing_on(process: _Process, words: tuple[str, ...]) -> bool:
    """Is it a wrapper, and the whole command (`probe` and `words`) the end of its own? Then it was typed for it."""
    at = len(process.args) - len(words)
    return (process.name in _WRAPPERS and bool(words) and at > 0 and process.args[at:] == words
            and os.path.basename(process.args[at - 1]) == "probe")


def _read(pid: int) -> _Process | None:
    """`pid` as the kernel shows it; None when it is gone, not ours to read, or not on Linux or macOS."""
    if pid <= 0:
        return None
    if sys.platform.startswith("linux"):
        return _read_linux(pid)
    return _read_darwin(pid) if sys.platform == "darwin" else None


def _read_linux(pid: int) -> _Process | None:
    folder = Path(f"/proc/{pid}")
    try:
        # `pid (name) state ppid pgrp session tty ...`: the name may hold spaces and parentheses.
        start, _, rest = (folder / "stat").read_text(errors="replace").rpartition(")")
        fields = rest.split()
        ignored = next(line.split()[1] for line in (folder / "status").read_text(errors="replace").splitlines() if line.startswith("SigIgn:"))
        args = (folder / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")[:-1]
    except (OSError, StopIteration):
        return None
    return _Process(pid, int(fields[1]), int(fields[2]), int(fields[4]) != 0, int(ignored, 16), start.partition("(")[2],
                    tuple(args), bool(int(fields[6]) & _FORKED_FLAG))


def _read_darwin(pid: int) -> _Process | None:
    import ctypes

    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    name, size = (ctypes.c_int * 4)(*_KINFO_NAME, pid), ctypes.c_size_t(_KINFO_SIZE)
    buffer = ctypes.create_string_buffer(_KINFO_SIZE)
    if lib.sysctl(name, 4, buffer, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0 or size.value != _KINFO_SIZE:
        return None
    parent, group, terminal = (struct.unpack_from("<i", buffer, at)[0] for at in (_PARENT_AT, _GROUP_AT, _TERMINAL_AT))
    called = buffer.raw[_NAME_AT:_NAME_AT + _NAME_SIZE].partition(b"\0")[0].decode("utf-8", "replace")
    ignored, flags = (struct.unpack_from("<I", buffer, at)[0] for at in (_IGNORED_AT, _FLAGS_AT))
    return _Process(pid, parent, group, terminal != -1, ignored, called, tuple(procid.read_args(pid) or ()),
                    not flags & _EXECUTED_FLAG)


def _read_files(pid: int) -> dict[int, tuple[int, int, int]] | None:
    """The mode, device and inode behind each file descriptor `pid` holds open; None when they can't be read. macOS
    leaves out pipes and sockets."""
    if sys.platform == "darwin":
        return _read_files_darwin(pid)
    found = {}
    try:
        for number in os.listdir(f"/proc/{pid}/fd"):
            try:
                file = os.stat(f"/proc/{pid}/fd/{number}")
            except FileNotFoundError:  # closed meanwhile
                continue
            found[int(number)] = (file.st_mode, file.st_dev, file.st_ino)
    except OSError:
        return None
    return found


def _read_files_darwin(pid: int) -> dict[int, tuple[int, int, int]] | None:
    """`<sys/proc_info.h>`: `proc_fdinfo` is 8 bytes (number, type), `vnode_fdinfo` 176 (24 of the open file, then the
    vnode's `vinfo_stat`: device, mode, links, inode)."""
    import ctypes

    lib = ctypes.CDLL("/usr/lib/libproc.dylib")
    buffer = ctypes.create_string_buffer(8 * 1024)
    size = lib.proc_pidinfo(pid, _LIST_FILES, ctypes.c_uint64(0), buffer, len(buffer))
    if size <= 0:
        return None
    found = {}
    for number, kind in struct.iter_unpack("<iI", buffer.raw[:size]):
        file = ctypes.create_string_buffer(176)
        if kind == _VNODE and lib.proc_pidfdinfo(pid, number, _READ_VNODE, file, len(file)) == len(file):
            device, mode, _, inode = struct.unpack_from("<IHHQ", file, 24)
            found[number] = (mode, device, inode)
    return found
