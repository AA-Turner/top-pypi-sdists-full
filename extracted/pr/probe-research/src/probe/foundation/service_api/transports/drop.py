"""The drop folder transport (service-only plan Q1 = A): a fenced caller whose sandbox refuses the socket writes its request as a file.

    <drop>/.<id>.tmp                   written, kept open for writing (the service names the writer by it)
    <drop>/requests/<id>.req.json      renamed in: {"v": 1, "pid", "pid_ns", "answer", "messages": [hello, request]}
    <drop>/answers/<answer>.ans.json   the service's answer: {"v": 1, "for": <id>, "messages": [hello's, request's]}

`<drop>` is `paths.get_drop_dir()` (0700, this user's); `requests/` holds only requests (launchd
starts the service while it holds any). `<id>` and `<answer>` are 32 random hex digits: the answer's
name the request carries, and its `for` must be the request's id. Every fenced session of this
user shares the folder (a known limit: one fenced agent can read or race another's; the fence
protects the machine from an agent, not agents of one user from each other). The service's twin is
`probe.service.server.connections.drop_door`. No file descriptors cross it: a call that needs the
caller's terminal says INTERACTIVE_NEEDS_TERMINAL. Each request carries its own hello (a fresh
connection to the service).

    <drop>/bodies/<name>.body          an `api.call` body past 512 KiB, or its answer's (N1-3, D-N1-13)

A sandboxed SDK's `api.call` names a body file it wrote (`save_body_file`) as `body_file`, and asks for its
answer's body in one (`body_sink_file`); the service opens the body file only as checked there (regular,
this user's, one link, the size named, never a link), removes it once it holds it, and names the answer's
in `body_file` (`take_body_file` checks it the same way and removes it). Only a service whose hello says
`Cap.DROP_BODIES` reads them.

SHARED_DROP_FOLDER (Q6 = A, the known limit above): a request (an SDK's carries its key) and a body file are
this user's, 0600, and removed as soon as they are read; a hostile sandboxed job of the same user may still
read or swap a sibling's in that window. Never another user's: the folder is 0700.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import stat
import time
import uuid
from collections.abc import Sequence

from probe.generated.units import BYTES_PER_MIB

from .. import paths, procid
from ..service_api import AnswerTimeout, ServiceError
from ..wire import MAX_LINE_BYTES, Method, build_hello, request
from .folder_watch import FolderWatch
from .transport import (INTERACTIVE_NEEDS_TERMINAL, Channel, DeadlinePassed, FdsUnsupportedError, Transport,
                        get_answer_deadline, set_answer_deadline)

DROP_V = 1
REQUEST_SUFFIX = ".req.json"
ANSWER_SUFFIX = ".ans.json"
TEMP_SUFFIX = ".tmp"
#: A request or an answer is at most this big (a hello and one request line, each at most a line).
MAX_DROP_BYTES = 2 * MAX_LINE_BYTES + 4096
#: What a drop call waits for its answer by default: room for the OS to start the service (D19).
DROP_TIMEOUT_S = 5.0
#: What a request may wait to be taken however long its answer may take (a fenced `probe ask --wait`):
#: no service running and none the OS starts fails in a minute, never at the answer's 30; a slow
#: activation on a loaded machine still has room. A service that read the request and stalled past
#: this before removing it would run what the caller calls not taken: a fenced command only reads or
#: asks (D30), and the window is one read.
TAKE_TIMEOUT_S = 60.0
#: Where no folder watch can be made (a kernel or sandbox refusing inotify): look this often.
FALLBACK_LOOK_S = 0.005
#: `api.call` bodies and answer bodies past the inline size (N1-3): `<drop>/bodies/<32 hex><BODY_SUFFIX>`.
DROP_BODIES_DIRNAME = "bodies"
BODY_SUFFIX = ".body"
BODY_NAME = re.compile(rf"^[0-9a-f]{{32}}{re.escape(BODY_SUFFIX)}\Z")
#: A body file is copied in and read back this much at a time.
BODY_CHUNK_BYTES = BYTES_PER_MIB
#: SHARED_DROP_FOLDER (Q6 = A): every request, answer and body file is this user's alone, and removed once read.
DROP_FILE_MODE = 0o600
#: How a drop file is made: new (never over one), never through a link, DROP_FILE_MODE.
NEW_FILE_FLAGS = os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
_READ_FLAGS = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
_DIR_FLAGS = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)


#: The shim's word on whether its caller may write the drop folder, set on `probe doctor`'s environment
#: (anthrogen 12-17 J). A report fact only, never a permission (`reports.get_sandbox_facts`).
CALLER_DROP_ACCESS_ENV = "PROBE_CALLER_DROP_ACCESS"
DROP_ACCESS_WORDS = frozenset({"writable", "not_writable", "missing"})


def get_caller_drop_access() -> str:
    """May this process write the drop folder? Asked of the OS (`access`), never by writing there: the service
    reads every file in it as a request."""
    try:
        folder = paths.get_drop_dir()
        if not folder.is_dir():
            return "missing"
        return "writable" if os.access(folder, os.W_OK | os.X_OK) else "not_writable"
    except OSError:
        return "not_writable"


def make_request_body(messages: list, answer: str) -> bytes:
    # Its pid namespace, so the service finds it from outside a sandbox that has its own; "" elsewhere.
    return json.dumps({"v": DROP_V, "pid": os.getpid(), "pid_ns": procid.get_pid_namespace() or "", "answer": answer,
                       "messages": messages}, separators=(",", ":")).encode("utf-8")


def read_answer_body(raw: bytes, ident: str) -> list:
    """The messages of the answer to the request `ident`; ValueError for anything else."""
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("v") != DROP_V or not isinstance(data.get("messages"), list):
        raise ValueError("not a drop answer")
    if data.get("for") != ident:
        raise ValueError("an answer to another request")
    return data["messages"]


class DropChannel(Channel):
    """Calls through the drop folder; every call is one request file and one answer file."""

    def __init__(self, folder, timeout: float, client: str, client_version: str, hello: dict | None = None) -> None:
        self.folder = folder
        self.requests = os.path.join(folder, paths.DROP_REQUESTS_DIRNAME)
        self.answers = os.path.join(folder, paths.DROP_ANSWERS_DIRNAME)
        self.timeout = timeout
        self.hello = {}
        #: A file the service writes the answer's body into (`bodies/<name>`): while it grows, the answer is not
        #: silent and its wait goes on, as the socket's progress events keep it (N1-3).
        self.progress_path: str | None = None
        #: Each request's hello: `hello` when the caller built its own (the SDK's, `handoff._build_hello`).
        self.hello_parameters = hello if hello is not None else build_hello(client, client_version)

    def call(self, method: str, parameters: dict | None = None, fds: Sequence[int] = ()) -> dict:
        if fds:
            raise FdsUnsupportedError(INTERACTIVE_NEEDS_TERMINAL)
        messages = [request(1, Method.HELLO, self.hello_parameters)]
        if method != Method.HELLO:
            messages.append(request(2, method, parameters))
        answers = self._exchange(messages)
        if not answers:
            raise ConnectionError("the Probe service answered nothing")
        hello = _read_reply(answers[0])
        self.hello = hello if isinstance(hello, dict) else {}  # kept even when the request itself was refused
        if method == Method.HELLO:
            return hello
        if len(answers) < 2:
            raise ConnectionError("the Probe service answered its hello only")
        return _read_reply(answers[-1])

    def close(self) -> None:
        pass

    def _exchange(self, messages: list) -> list:
        """Write the request, keep it open, wait for the answer by `timeout`."""
        ident, token = uuid.uuid4().hex, uuid.uuid4().hex
        temp = os.path.join(self.folder, f".{ident}{TEMP_SUFFIX}")
        asked = os.path.join(self.requests, f"{ident}{REQUEST_SUFFIX}")
        answer = os.path.join(self.answers, f"{token}{ANSWER_SUFFIX}")
        deadline = time.monotonic() + self.timeout
        take_by = min(deadline, time.monotonic() + TAKE_TIMEOUT_S)
        try:
            watch = FolderWatch(self.answers)
        except OSError:
            watch = None
        try:
            fd = os.open(temp, os.O_WRONLY | NEW_FILE_FLAGS, DROP_FILE_MODE)
        except BaseException:  # a full disk: never one watch left open per failed request
            if watch is not None:
                watch.close()
            raise
        try:
            write_all(fd, memoryview(make_request_body(messages, token)))
            os.rename(temp, asked)
            return read_answer_body(_wait_for(answer, asked, deadline, watch, take_by,
                                              _make_progress_check(self.progress_path),
                                              until=get_answer_deadline()), ident)
        finally:
            os.close(fd)  # held until now: the service names the writer by this open file
            with contextlib.suppress(OSError):
                os.unlink(temp)
            if watch is not None:
                watch.close()


class DropTransport(Transport):
    """The drop folder; OSError when it is not this user's private folder (no service ever ran)."""

    def connect(self, timeout: float = DROP_TIMEOUT_S, *, client: str, client_version: str,
                hello: dict | None = None) -> DropChannel:
        folder = paths.get_drop_dir()
        for each in (folder, paths.get_drop_requests_dir(), paths.get_drop_answers_dir()):
            paths.require_private(each)
        return DropChannel(str(folder), timeout, client, client_version, hello)

    def ask_hello(self, hello: dict, *, client: str, client_version: str) -> object:
        """The service's answer to `hello` alone. With no caller's deadline it has the whole take window, as any
        request's (a service the OS starts for it may take over 10 s); under one (`set_answer_deadline`) it is a side
        ask, and takes at most DROP_TIMEOUT_S and half the time left, so the caller's own request keeps its time.
        None when nothing answered it in that whole window: none took it, or one took it and hung (a frozen home).
        Raises when that is unknown: `NotTaken` with `is_cut`, or `DeadlinePassed` (the deadline ended it sooner)."""
        until = get_answer_deadline()
        if until is not None:
            now = time.monotonic()
            until = now + min(DROP_TIMEOUT_S, max(0.0, until - now) / 2)
        try:
            with set_answer_deadline(until):
                return self.connect(TAKE_TIMEOUT_S + DROP_TIMEOUT_S, client=client, client_version=client_version,
                                    hello=hello).call(Method.HELLO)
        except NotTaken as exc:
            if exc.is_cut:
                raise
            return None
        except DeadlinePassed:
            raise
        except AnswerTimeout:
            return None


# -- body files (N1-3) ------------------------------------------------------------------


def save_body_file(source: bytes | tuple[int, int, int]) -> str:
    """Write an `api.call` body into a new body file: `source` is the bytes, or `(fd, offset, length)` of an open
    file (read by `pread`, its offset never moved). Its name. OSError when it cannot be written (a full disk: the
    call was never sent); ValueError when the open file is shorter than `length`. Nothing is left on a failure."""
    name = make_body_name()
    folder = _open_bodies_dir()
    try:
        fd = os.open(name, os.O_WRONLY | NEW_FILE_FLAGS, DROP_FILE_MODE, dir_fd=folder)
        try:
            try:
                _copy_body(source, fd)
            finally:
                os.close(fd)  # a quota's ENOSPC can come at the close
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(name, dir_fd=folder)
            raise
    finally:
        os.close(folder)
    return name


def make_body_name() -> str:
    """A new body file's name in `bodies/` (`BODY_NAME`)."""
    return f"{uuid.uuid4().hex}{BODY_SUFFIX}"


def take_body_file(name: object, size: object):
    """The service's answer body file `name` of `size` bytes, open for reading and removed (`open_body_file`).
    OSError / ValueError for anything else."""
    if not isinstance(name, str) or not BODY_NAME.match(name):
        raise ValueError("not a body file's name")
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        raise ValueError("a body file's size is a count of bytes")
    folder = _open_bodies_dir()
    try:
        return os.fdopen(open_body_file(folder, name, size, os.getuid()), "rb")
    finally:
        os.close(folder)


def open_body_file(bodies_fd: int, name: str, size: int, uid: int) -> int:
    """The body file `name` in `bodies/` (held as `bodies_fd`), open for reading and removed: only a regular file
    of `uid`'s with one link (never a second link of a file elsewhere) of exactly `size` bytes, never through a
    link nor blocking on a FIFO. OSError (PermissionError when it is not one) before any byte is read."""
    fd = os.open(name, _READ_FLAGS, dir_fd=bodies_fd)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != uid or st.st_nlink != 1:
            raise PermissionError(f"{name} is not a body file (one link, a regular file of this user's)")
        if st.st_size != size:
            raise PermissionError(f"{name} has {st.st_size} bytes, not {size}")
        with contextlib.suppress(OSError):
            os.unlink(name, dir_fd=bodies_fd)
    except BaseException:
        os.close(fd)
        raise
    return fd


def remove_body_file(name: str) -> None:
    """Remove the body file `name` this process wrote (the service took it, or never will). Never raises."""
    with contextlib.suppress(OSError, ValueError):
        folder = _open_bodies_dir()
        try:
            os.unlink(name, dir_fd=folder)
        finally:
            os.close(folder)


def _open_bodies_dir() -> int:
    """`<drop>/bodies`, held open (never through a link): this user's alone, or PermissionError."""
    fd = os.open(os.path.join(paths.get_drop_dir(), DROP_BODIES_DIRNAME), _DIR_FLAGS)
    st = os.fstat(fd)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        os.close(fd)
        raise PermissionError("the drop folder's bodies folder is not this user's private folder")
    return fd


def _copy_body(source: bytes | tuple[int, int, int], fd: int) -> None:
    if isinstance(source, (bytes, bytearray, memoryview)):
        write_all(fd, memoryview(source))
        return
    from_fd, offset, length = source
    done = 0
    while done < length:
        chunk = os.pread(from_fd, min(BODY_CHUNK_BYTES, length - done), offset + done)
        if not chunk:
            raise ValueError(f"the file is shorter than its body ({done} of {length} bytes)")
        write_all(fd, memoryview(chunk))
        done += len(chunk)


def write_all(fd: int, data: memoryview) -> None:
    """Write all of `data` (a write may take only part of it)."""
    while data:
        data = data[os.write(fd, data):]


def _make_progress_check(path: str | None):
    """`is_progressing()`: has `path` (an answer body file) been written since the last look (the first look: since
    it was made, which is when the service took the request)? None without one."""
    if path is None:
        return None
    seen: list = [(0, None)]

    def is_progressing() -> bool:
        try:
            st = os.lstat(path)
        except OSError:
            return False  # not made yet: the request is not taken, or its call ended
        mark, seen[0] = seen[0], (st.st_size, st.st_mtime_ns)
        return seen[0] != mark and st.st_size > 0

    return is_progressing


class NotTaken(ConnectionRefusedError):
    """No service took the request: it was withdrawn after `untaken_s` seconds in the folder; `is_cut`: by the caller's
    deadline (`set_answer_deadline`), before its own take window ran out."""

    def __init__(self, untaken_s: float, *, is_cut: bool = False) -> None:
        super().__init__(f"no Probe service took the request in {untaken_s:.1f}s")
        self.untaken_s = untaken_s
        self.is_cut = is_cut

    @property
    def is_silent(self) -> bool:
        """Did the service have time to start and take it (`DROP_TIMEOUT_S`), whoever's deadline withdrew it? A
        wait a caller's short deadline cut is that caller's clock, never a silent service."""
        return self.untaken_s >= DROP_TIMEOUT_S


def _wait_for(answer: str, asked: str, deadline: float, watch: FolderWatch | None,
              take_by: float | None = None, is_progressing=None, *, until: float | None = None) -> bytes:
    """The answer's bytes once it is there; `NotTaken` when the request was not taken
    by `take_by` (or the deadline; it is withdrawn), AnswerTimeout when it was and no answer came by (`DeadlinePassed`
    when `until` cut that wait short)
    the deadline, unless `is_progressing()` (its answer's body file grew since the last look: the wait
    starts again). Never past `until`, the caller's own deadline: a request still not taken then is withdrawn.
    The service removes a request once it reads it: taken is `asked` gone."""
    asked_at = time.monotonic()
    span = deadline - asked_at
    own_deadline = deadline  # the answer's own wait, which progress renews; `until` may cut it sooner
    take_by = deadline if take_by is None else min(take_by, deadline)
    is_cut = until is not None and until < take_by  # the caller's deadline withdraws it before its own window
    deadline = deadline if until is None else min(deadline, until)
    take_by = min(take_by, deadline)
    while True:
        raw = _take(answer)
        if raw is not None:
            return raw
        now = time.monotonic()
        if take_by is not None and now >= take_by:
            try:
                os.unlink(asked)
            except FileNotFoundError:
                take_by = None  # taken: its answer may take until the deadline
            else:
                raise NotTaken(now - asked_at, is_cut=is_cut)
        left = deadline - now
        if (left <= 0 and take_by is None and is_progressing is not None and (until is None or now < until)
                and is_progressing()):
            own_deadline = now + span
            deadline = own_deadline if until is None else min(own_deadline, until)
            left = deadline - now
        if left <= 0:
            if until is not None and until < own_deadline:
                raise DeadlinePassed("the caller's deadline passed before the Probe service answered")
            raise AnswerTimeout("the Probe service took the request and did not answer in time")
        wait = left if take_by is None else max(0.0, min(left, take_by - now))
        if watch is not None:
            watch.wait(wait)
        else:
            time.sleep(min(wait, FALLBACK_LOOK_S))


def _take(path: str) -> bytes | None:
    """The answer file's bytes, removed; None when it is not there yet. Only a regular file of this user's."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0))
    except FileNotFoundError:
        return None
    try:
        st = os.fstat(fd)
        if st.st_uid != os.getuid() or not (st.st_mode & 0o170000 == 0o100000):
            raise PermissionError(f"{path} is not this user's answer")
        raw = os.read(fd, MAX_DROP_BYTES + 1)
    finally:
        os.close(fd)
    with contextlib.suppress(OSError):
        os.unlink(path)
    if len(raw) > MAX_DROP_BYTES:
        raise ConnectionError("the Probe service's answer is too big")
    return raw


def _read_reply(message: object) -> object:
    if not isinstance(message, dict):
        raise ConnectionError("the Probe service answered something other than a JSON object")
    if "error" in message:
        failure = message["error"] or {}
        raise ServiceError(int(failure.get("code", 0)), str(failure.get("message", "")), failure.get("data"))
    return message.get("result")
