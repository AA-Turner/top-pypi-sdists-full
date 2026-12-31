"""SignalSender: which process sent this one a signal, as the kernel recorded it (DESIGN.md).

The recorder (`recorder.c`, built per arch into ``lib/``) saves the sender at delivery; anywhere it
is missing (macOS, musl, another arch) every read is None and callers keep their old behaviour."""

from __future__ import annotations

import ctypes
import os
import platform
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.compat.compat import StrEnum
from probe.generated.units import BYTES_PER_MIB

#: Where release.yml puts the built recorders, one per arch: ``recorder-<arch>.so``.
_LIB_DIR = Path(__file__).resolve().parent / "lib"
_ARCHES = {"x86_64": "x86_64", "amd64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}
#: The most of a sender's environment read for its session: environments are a few KB.
_ENVIRON_CAP_BYTES = BYTES_PER_MIB
#: The most of a sender's name read: the kernel keeps 15 bytes and a newline.
_COMM_CAP_BYTES = 64
#: The most of a sender's command line read: its name is in the first few arguments.
_CMDLINE_CAP_BYTES = 4096
#: The longest name returned: the server keeps 64 characters (`SENDER_NAME_MAX_CHARS`).
_NAME_MAX_CHARS = 64
#: Programs whose name is the script they run, not their own (`pick_launcher_name`): ``python3.13t``,
#: ``python3.12-dbg`` and ``pypy3`` too.
_PYTHON = re.compile(r"^(python|pypy)[0-9.]*[a-z]?(-dbg)?$")
_SHELLS = frozenset({"sh", "bash", "dash", "zsh"})
#: Letters of a single-dash option group whose value is the rest of the group or the next argument
#: (``-W ignore``, ``-Wignore``; a shell's ``-eo pipefail``).
_PYTHON_VALUE_LETTERS = frozenset("WXQ")
_SHELL_VALUE_LETTERS = frozenset("oO")
#: Letters of an option group after which the next arguments are code or data, never a script's name: inline code
#: (``-c``, ``bash -lc``, ``python3 -uc``), and a shell's ``-s`` (script from stdin, the arguments are its data:
#: ``curl … | bash -s hf_token``). Python's ``-s`` only skips the user site, so it is not one.
_PYTHON_CODE_LETTERS = frozenset("c")
_SHELL_CODE_LETTERS = frozenset("cs")
#: Whole options whose value is the next argument.
_PYTHON_VALUE_OPTIONS = frozenset({"--check-hash-based-pycs"})
_SHELL_VALUE_OPTIONS = frozenset({"-o", "-O", "+o", "+O", "--rcfile", "--init-file"})
#: What a name may hold. Anything else (a space, ``=``) is a piece of inline code or an
#: environment assignment, possibly a secret: the name falls back to the thread's.
_NAME = re.compile(r"^[A-Za-z0-9._+\-@:]+$")


class SenderKind(StrEnum):
    """Who sent a SIGTERM that is no stop on purpose (`Sent.get_kind`): `probe_finish.sender`, kept by the server as
    `run_interruptions.sender` (`app/runs/lifecycle/interruptions/schemas.py` `SignalSenderKind`, 0611's CHECK)."""

    #: This process's parent: a launcher such as torchrun stopping its ranks, `timeout`, a wrapper.
    PARENT = "parent"
    #: pid 0: outside this pid namespace (the container runtime, the kubelet, `docker stop`).
    OUTSIDE = "outside"
    #: pid 1 that is not the launcher: the namespace's init.
    INIT = "init"
    #: This process signalled itself.
    SELF = "self"
    #: A process of another user: a root daemon (earlyoom), a teammate's account.
    OTHER_USER = "other_user"
    #: The kernel itself (``si_code`` > 0): no process sent it.
    KERNEL = "kernel"


@dataclass(frozen=True)
class Sent:
    """The last sender of a signal: its pid, real uid and ``si_code``, this process's parent when
    it arrived, and its parent when the recorder was first armed (a supervisor that signals and
    exits can leave this process reparented before the signal even lands)."""

    pid: int
    uid: int
    code: int
    parent: int = -1
    armed_parent: int = -1

    def is_another_local_process(self) -> bool:
        """Sent with kill() by another process of this user in this pid namespace: not the kernel
        (``si_code`` > 0), not this process, not its parent (a supervisor such as torchrun), not 0
        (outside this pid namespace: a container runtime, the kubelet) and not 1 (init)."""
        if self.code > 0 or self.uid != os.getuid():
            return False
        return self.pid not in (0, 1, os.getpid(), self.parent, self.armed_parent, os.getppid())

    def get_kind(self) -> SenderKind | None:
        """Which of `is_another_local_process`'s refusals this sender is; None exactly when it is another local
        process (a stop on purpose). Where two hold, the pid speaks first: a non-root job's container runtime (pid
        0, uid 0) is `outside` and a launcher of another uid is the `parent`, never `other_user`. Pid 1 is the
        parent only when it was the parent at the first arm (a launcher that is a container's pid 1); one this
        process was reparented to is `init`."""
        if self.code > 0:
            return SenderKind.KERNEL
        if self.pid == 0:
            return SenderKind.OUTSIDE
        if self.pid == os.getpid():
            return SenderKind.SELF
        if self.pid == 1:
            return SenderKind.PARENT if self.armed_parent == 1 else SenderKind.INIT
        if self.pid in (self.parent, self.armed_parent, os.getppid()):
            return SenderKind.PARENT
        if self.uid != os.getuid():
            return SenderKind.OTHER_USER
        return None


class SignalSender:
    """The loaded recorder. One per process (`load_sender`)."""

    def __init__(self, library: ctypes.CDLL) -> None:
        self._arm = library.probe_sender_arm
        self._arm.argtypes = [ctypes.c_int]
        self._arm.restype = ctypes.c_int
        self._is_armed = library.probe_sender_is_armed
        self._is_armed.argtypes = [ctypes.c_int]
        self._is_armed.restype = ctypes.c_int
        self._last = library.probe_sender_last
        self._last.argtypes = [
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_uint),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
        ]
        self._last.restype = ctypes.c_ulong
        #: Per signal, the delivery count already read (or current when re-armed): only a newer
        #: delivery is this signal's sender.
        self._read_counts: dict[int, int] = {}
        #: (this process, its parent) at the first arm: a fork arms again with its own.
        self._armed_by: tuple[int, int] | None = None

    def install(self, signum: int) -> bool:
        """Stand in front of the handler ``signum`` has now. Again after a ``signal.signal`` put
        CPython's own back (Lightning's ``fit()``). True when armed afterwards."""
        result = self._arm(int(signum))
        if result == 2:
            # Newly in front: what arrived while it was not is no sender of a later signal.
            self._read_counts[int(signum)] = self._read_count(int(signum))
        if result in (1, 2) and (self._armed_by is None or self._armed_by[0] != os.getpid()):
            self._armed_by = (os.getpid(), os.getppid())
        return result in (1, 2)

    def read_last(self, signum: int) -> Sent | None:
        """The sender of the latest ``signum`` not read before; None when none arrived through the
        recorder since, or it is not in front now (a handler set since took the signal, and an
        older unread delivery would name the wrong sender)."""
        count, sent = self._read_raw(int(signum))
        is_fresh = count != self._read_counts.get(int(signum), 0)
        self._read_counts[int(signum)] = count
        if not is_fresh or not self._is_armed(int(signum)):
            return None
        return sent

    def _read_raw(self, signum: int) -> tuple[int, Sent]:
        pid, uid, code, parent = ctypes.c_int(), ctypes.c_uint(), ctypes.c_int(), ctypes.c_int()
        count = int(self._last(
            signum, ctypes.byref(pid), ctypes.byref(uid), ctypes.byref(code), ctypes.byref(parent)
        ))
        armed = self._armed_by
        armed_parent = armed[1] if armed is not None and armed[0] == os.getpid() else -1
        return count, Sent(pid=pid.value, uid=uid.value, code=code.value, parent=parent.value,
                           armed_parent=armed_parent)

    def _read_count(self, signum: int) -> int:
        return self._read_raw(signum)[0]


_loaded: SignalSender | None = None
_has_tried = False


def load_sender() -> SignalSender | None:
    """This process's recorder, loaded once; None where none is built or it will not load."""
    global _loaded, _has_tried
    if _has_tried:
        return _loaded
    _has_tried = True
    arch = _ARCHES.get(platform.machine().lower())
    if not sys.platform.startswith("linux") or arch is None:
        return None
    try:
        _loaded = SignalSender(ctypes.CDLL(str(_LIB_DIR / f"recorder-{arch}.so")))
    except (OSError, AttributeError):
        _loaded = None
    return _loaded


def read_comm(pid: int) -> str | None:
    """The sender's name as the kernel keeps it (``/proc/<pid>/comm``: at most 15 characters, e.g. ``torchrun``);
    None when it is gone or unreadable. Plain syscalls: called from the SIGTERM handler (DESIGN.md)."""
    if pid <= 0:
        return None
    try:
        fd = os.open(f"/proc/{pid}/comm", os.O_RDONLY)
    except OSError:
        return None
    try:
        raw = os.read(fd, _COMM_CAP_BYTES)
    except OSError:
        return None
    finally:
        os.close(fd)
    return raw.decode("utf-8", "replace").strip() or None


def read_name(pid: int) -> str | None:
    """The sender's readable name: the program its command line runs (``torchrun``, ``srun``, or for an
    interpreter the script or ``-m`` module, `pick_launcher_name`), else `read_comm` (no command line, ``-c``).
    Not ``/proc/<pid>/comm`` first: that is the main thread's name, which a launcher may rename (torch's elastic
    agent names it ``pt_elastic``). At most 64 characters; None when it is gone or unreadable. Plain syscalls:
    called from the SIGTERM handler (DESIGN.md)."""
    if pid <= 0:
        return None
    name = pick_launcher_name(_read_cmdline(pid)) or read_comm(pid)
    return name[:_NAME_MAX_CHARS] if name else None


def pick_launcher_name(argv: list[str]) -> str | None:
    """The name a person knows a launcher by, from its command line: the program (``srun``), or for a Python
    interpreter or a shell the script it runs (``/venv/bin/torchrun`` through its shebang: ``torchrun``) or Python's
    ``-m`` module (``torch.distributed.run``). None for inline code (a ``c`` in any option group: ``-c``,
    ``bash -lc``, ``python3 -uc``), a shell's script from stdin (an ``s`` in its option group: ``bash -s ARG``),
    code from stdin (``-``), an empty command line, and a name holding anything but `_NAME`'s characters: no piece
    of the command line other than a program's name is ever returned."""
    if not argv:
        return None
    exe = os.path.basename(argv[0])
    is_python = _PYTHON.match(exe) is not None
    if not is_python and exe not in _SHELLS:
        return _clean_name(exe)
    value_letters = _PYTHON_VALUE_LETTERS if is_python else _SHELL_VALUE_LETTERS
    value_options = _PYTHON_VALUE_OPTIONS if is_python else _SHELL_VALUE_OPTIONS
    code_letters = _PYTHON_CODE_LETTERS if is_python else _SHELL_CODE_LETTERS
    args = iter(argv[1:])
    for arg in args:
        if arg in value_options:
            next(args, None)
        elif arg == "--":
            script = next(args, None)
            return _clean_name(os.path.basename(script)) if script is not None else _clean_name(exe)
        elif arg == "-":
            return None
        elif arg.startswith("--"):
            continue
        elif arg.startswith("-") or (not is_python and arg.startswith("+")):
            letters = arg[1:]
            for at, letter in enumerate(letters):
                rest = letters[at + 1:]
                if letter in code_letters:
                    return None
                if is_python and letter == "m":
                    return _clean_name(rest or next(args, None) or exe)
                if letter in value_letters:
                    if not rest:
                        next(args, None)
                    break
        else:
            return _clean_name(os.path.basename(arg))
    return _clean_name(exe)


def _clean_name(name: str | None) -> str | None:
    """``name`` when it reads as a program, script or module name (`_NAME`); None otherwise."""
    return name if name and _NAME.match(name) else None


def _read_cmdline(pid: int) -> list[str]:
    """``/proc/<pid>/cmdline`` split into its arguments, at most `_CMDLINE_CAP_BYTES`; empty when it is gone,
    unreadable or a kernel thread."""
    try:
        fd = os.open(f"/proc/{pid}/cmdline", os.O_RDONLY)
    except OSError:
        return []
    chunks: list[bytes] = []
    size = 0
    try:
        while size < _CMDLINE_CAP_BYTES:
            chunk = os.read(fd, _CMDLINE_CAP_BYTES - size)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
    except OSError:
        return []
    finally:
        os.close(fd)
    raw = b"".join(chunks).rstrip(b"\0")
    return [arg.decode("utf-8", "replace") for arg in raw.split(b"\0")] if raw else []


def read_session(pid: int) -> str | None:
    """The coding-agent session the sender ran in, from its environment; None when it is gone,
    unreadable or ran in none. Plain syscalls: called from the SIGTERM handler (DESIGN.md)."""
    if pid <= 1:
        return None
    try:
        fd = os.open(f"/proc/{pid}/environ", os.O_RDONLY)
    except OSError:
        return None
    chunks: list[bytes] = []
    size = 0
    try:
        while size < _ENVIRON_CAP_BYTES:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
    except OSError:
        return None
    finally:
        os.close(fd)
    env: dict[str, str] = {}
    for item in b"".join(chunks).split(b"\0"):
        key, sep, value = item.partition(b"=")
        if sep:
            env[key.decode("utf-8", "replace")] = value.decode("utf-8", "replace")
    from ....agent_session import session_id_from_env

    return session_id_from_env(env)
