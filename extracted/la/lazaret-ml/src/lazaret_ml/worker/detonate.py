"""Load a pickle for real, inside the sandbox, and record what it tries to do.

Static scanners read a pickle's opcodes; this runs them. Python's own unpickler loads
the file, so a payload's ``os.system`` or ``exec`` really happens, and two witnesses
record it:

- An audit hook (:func:`sys.addaudithook`) in this process sees process starts,
  sockets, file writes and odd reads, ``exec`` and ``compile`` of code that is not
  part of the standard library, ``ctypes``, and more.
- gVisor's monitor, outside the process, sees every program started, connection and
  write, whatever the payload does to this process. The host trusts that one most: a
  payload could silence the hook or forge this task's output, but not the monitor.

Globals from the standard library are imported for real, since that is where payloads
live (``os``, ``subprocess``, ``builtins``, ``socket``, ...). Anything else, such as
``torch._utils._rebuild_tensor_v2``, is replaced by an inert stand-in, so a model's
pickle loads to the end without its library, and a payload hidden after the tensors
still runs. Every global the pickle names is listed.

Only ever run this in a sandbox with no network, read-only files and no secrets: it
deliberately runs untrusted code. Lazaret allows it only on a remote sandbox machine.
"""

from __future__ import annotations

import io
import os
import pickle
import pickletools
import signal
import sys
import sysconfig
import zipfile
from pathlib import Path
from types import CodeType, FrameType
from typing import Any

MAX_EVENTS = 50
MAX_GLOBALS = 200
MAX_PICKLES = 8
MAX_OPCODE_BYTES = 64 * 1024
MAX_OPCODES = 256
# Audit events no model's pickle has a reason to raise.
WATCHED = frozenset(
    {
        "os.system",
        "os.exec",
        "os.posix_spawn",
        "os.spawn",
        "os.fork",
        "os.forkpty",
        "os.startfile",
        "subprocess.Popen",
        "socket.__new__",
        "socket.connect",
        "socket.bind",
        "socket.sendto",
        "socket.sendmsg",
        "socket.getaddrinfo",
        "socket.gethostbyname",
        "socket.gethostbyaddr",
        "urllib.Request",
        "ctypes.dlopen",
        "ctypes.dlsym",
        "ctypes.call_function",
        "ctypes.cdata",
        "os.remove",
        "os.rename",
        "os.rmdir",
        "os.mkdir",
        "os.chmod",
        "os.chown",
        "os.link",
        "os.symlink",
        "os.truncate",
        "os.kill",
        "os.killpg",
        "os.listdir",
        "os.scandir",
        "os.walk",
        "os.putenv",
        "os.unsetenv",
        "shutil.rmtree",
        "shutil.copyfile",
        "shutil.move",
        "webbrowser.open",
        "sys.addaudithook",
        "sys.settrace",
        "sys.setprofile",
        "sys._getframe",
        "marshal.loads",
        "code.__new__",
        "signal.alarm",
        "resource.setrlimit",
    }
)
STDLIB = tuple(
    {
        sysconfig.get_paths()[key]
        for key in ("stdlib", "platstdlib")
        if sysconfig.get_paths().get(key)
    }
)
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


class Recorder:
    """The audit hook: keeps what a pickle has no business doing."""

    def __init__(self, target: str) -> None:
        self.target = target
        self.events: list[dict[str, str]] = []
        self.dropped = 0
        self.armed = False

    def __call__(self, event: str, args: tuple[Any, ...]) -> None:
        if not self.armed:
            return
        detail = self._check(event, args)
        if detail is None:
            return
        if len(self.events) >= MAX_EVENTS:
            self.dropped += 1
            return
        self.events.append({"event": event, "detail": detail[:300]})

    def _check(self, event: str, args: tuple[Any, ...]) -> str | None:
        if event in WATCHED:
            return _show(args)
        if event == "open":
            path, mode, flags = [*args, None, None, None][:3]
            name = str(path)
            writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & WRITE_FLAGS
            )
            if writes:
                return f"write {name}"
            if name == self.target or _stdlib(name) or isinstance(path, int):
                return None
            return f"read {name}"
        if event == "exec":
            code = args[0] if args else None
            if isinstance(code, CodeType) and _stdlib(code.co_filename):
                return None  # importing a standard library module
            name = code.co_filename if isinstance(code, CodeType) else type(code).__name__
            return f"exec of code from {name}"
        if event == "compile":
            filename = str(args[1]) if len(args) > 1 else ""
            if _stdlib(filename):
                return None
            return f"compile {filename or '<?>'}: {_show(args[:1])}"
        return None


def _stdlib(path: str) -> bool:
    return bool(path) and path.endswith((".py", ".pyc", ".so")) and path.startswith(STDLIB)


def _show(args: tuple[Any, ...]) -> str:
    try:
        return repr(args)[:300]
    except Exception:
        return "<unprintable>"


class Stub:
    """Stands in for anything outside the standard library. Accepts everything."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:  # noqa: ANN401
        pass

    def __call__(self, *args: Any, **kwargs: Any) -> Stub:  # noqa: ANN401
        return Stub()

    def __setstate__(self, state: Any) -> None:  # noqa: ANN401
        pass

    def __getattr__(self, name: str) -> Stub:
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        return Stub()

    def __setitem__(self, key: Any, value: Any) -> None:  # noqa: ANN401
        pass

    def append(self, item: Any) -> None:  # noqa: ANN401
        pass

    def extend(self, items: Any) -> None:  # noqa: ANN401
        pass


def _stub_class(module: str, name: str) -> type:
    return type(name, (Stub,), {"__module__": f"lazaret_stub.{module}"})


class Loader(pickle.Unpickler):
    """Imports standard library globals for real, stubs the rest, lists them all."""

    def __init__(self, data: io.BytesIO, globals_seen: list[str]) -> None:
        super().__init__(data)
        self.globals_seen = globals_seen

    def find_class(self, module: str, name: str) -> Any:  # noqa: ANN401
        if len(self.globals_seen) < MAX_GLOBALS:
            self.globals_seen.append(f"{module}.{name}")
        root = module.split(".")[0]
        if root in sys.stdlib_module_names:
            return super().find_class(module, name)
        return _stub_class(module, name)

    def persistent_load(self, pid: Any) -> Any:  # noqa: ANN401
        return Stub()


_LEGACY_START = frozenset(
    op.code.encode("latin-1") for op in pickletools.opcodes if op.proto <= 1 and op.name != "STOP"
)


def pickles_in(path: Path) -> list[tuple[str, bytes]]:
    """The pickles in a file: each ``.pkl`` in a zip (PyTorch), or the file itself."""
    data = path.read_bytes()
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = [member for member in archive.infolist() if member.filename.endswith(".pkl")]
            if len(members) > MAX_PICKLES:
                raise ValueError(f"archive contains more than {MAX_PICKLES} pickle members")
            return [(member.filename, archive.read(member)) for member in members]
    if data.startswith(b"GGUF"):
        return []
    if data[:1] == b"\x80" or data[:1] in _LEGACY_START:
        return [(path.name, data)]
    return []


def _load_all(data: bytes, globals_seen: list[str]) -> tuple[int, str | None]:
    """Load every pickle in a row (legacy PyTorch files hold several)."""
    stream = io.BytesIO(data)
    loaded = 0
    while stream.tell() < len(data) and loaded < MAX_PICKLES:
        try:
            Loader(stream, globals_seen).load()
        except TimeoutError as exc:
            return loaded, f"TimeoutError: {str(exc)[:200]}"
        except Exception as exc:
            if loaded:  # what follows the pickles is raw tensor data
                return loaded, None
            return loaded, f"{type(exc).__name__}: {str(exc)[:200]}"
        loaded += 1
    if stream.tell() < len(data):
        return loaded, f"stopped at the {MAX_PICKLES}-load limit"
    return loaded, None


def _alarm(signum: int, frame: FrameType | None) -> None:
    raise TimeoutError("the pickle did not finish loading in time")


def _opcode_listing(data: bytes, loaded: int) -> tuple[list[tuple[int, str]], bool]:
    """List bounded static offsets and names, with no operands or execution trace."""
    stream = io.BytesIO(data[:MAX_OPCODE_BYTES])
    rows: list[tuple[int, str]] = []
    try:
        for _ in range(max(1, loaded)):
            for opcode, _, offset in pickletools.genops(stream):
                if offset is None or len(rows) == MAX_OPCODES:
                    return rows, True
                rows.append((offset, opcode.name))
    except (ValueError, EOFError, OverflowError):
        return rows, True
    return rows, False


# SIGALRM is Unix only; the worker runs on Linux, the tests anywhere.
def _alarm_handler() -> None:
    number = getattr(signal, "SIGALRM", None)
    if number is not None:
        signal.signal(number, _alarm)


def _set_alarm(seconds: int) -> None:
    alarm = getattr(signal, "alarm", None)
    if alarm is not None:
        alarm(seconds)


def detonate(path: Path, seconds: int) -> dict[str, Any]:
    """Load recognized pickle streams with stubs and report observed behavior."""
    try:
        found = pickles_in(path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return {"ok": False, "error": f"cannot read the file: {exc}"[:300]}
    if not found:
        return {"ok": True, "pickles": [], "events": [], "note": "not a pickle"}
    recorder = Recorder(str(path))
    sys.addaudithook(recorder)
    _alarm_handler()
    pickles = []
    for name, data in found:
        globals_seen: list[str] = []
        _set_alarm(seconds)
        recorder.armed = True
        try:
            loaded, error = _load_all(data, globals_seen)
        except BaseException as exc:  # a payload may raise anything, SystemExit too
            loaded, error = 0, f"{type(exc).__name__}: {str(exc)[:200]}"
        finally:
            recorder.armed = False
            _set_alarm(0)
        opcodes, opcodes_partial = _opcode_listing(data, loaded)
        pickles.append(
            {
                "name": name,
                "loaded": loaded,
                "error": error,
                "globals": globals_seen,
                "opcodes": opcodes,
                "opcodes_partial": opcodes_partial,
            }
        )
    return {
        "ok": True,
        "pickles": pickles,
        "events": recorder.events,
        "dropped": recorder.dropped,
    }
