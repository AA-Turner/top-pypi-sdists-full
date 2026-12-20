"""The client for a session's ``sandbox-server``: commands and files.

A thin layer over the generated Connect stubs (``internal.sandbox.v2``); it
needs only what flyte already ships (``connectrpc``, ``protobuf``).

A session can stop answering for a few seconds while it keeps running: its
node agent is redeployed, or the network drops. A call that fails without
reaching the sandbox is retried for up to :data:`RECONNECT_SECONDS`, for as
long as the session is still running. Every call has a deadline, so a
sandbox that accepts a call and never answers fails it rather than hangs it.
A command's stream has none, as a command may be quiet for as long as it
runs: while it is quiet, the session is checked every
:data:`QUIET_CHECK_SECONDS`, and the command fails once the session has ended.

A command from :meth:`SandboxClient.run` with ``attach=True`` (what
``Sandbox.start`` asks for) is named, so the sandbox keeps it running when
its caller goes away and a broken stream attaches to it again, from the
output already received. One without (``Sandbox.run``) streams with
backpressure, and the sandbox kills it when its caller hangs up: so a
snapshot or suspend, which resets the sandbox's connections, cuts a ``run()``
in flight, while ``start()`` commands keep running. Nothing tells a command
without a name from one started again, so one is sent again only after a
failure that shows the sandbox never got it (:func:`never_started`).
"""

from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass
from typing import Any, AsyncIterator, Awaitable, Callable, Dict, Optional, TypeVar, Union

from connectrpc.code import Code
from connectrpc.errors import ConnectError

from flyteplugins.union.errors import (
    SandboxCommandFailed,
    SandboxCommandTimedOut,
    SandboxProcessError,
    SandboxUsageError,
)
from flyteplugins.union.internal.sandbox.v2 import sandbox_pb2 as pb
from flyteplugins.union.internal.sandbox.v2.sandbox_connect import SandboxServiceClient, SessionServiceClient

#: The session's working directory inside the sandbox.
WORK_DIR = "/work"

#: How long a call keeps trying a session that is running but not answering.
RECONNECT_SECONDS = 60.0

#: The deadline of each try of a call: one that hangs fails, and is tried again.
CALL_SECONDS = 60.0

#: The deadline of a call moving a file's bytes, which may be large.
TRANSFER_SECONDS = 600.0

#: The most one file moves in one call: the sandbox's own limit
#: (``--max-put-bytes-mb``). A larger file is refused before it is read.
MAX_TRANSFER_BYTES = 512 << 20

#: How long a re-attached stream must stay up for its next break to get a
#: whole reconnect window of its own, rather than what is left of the last.
STABLE_ATTACH_SECONDS = 5.0

#: The most of a command's output kept, per stream: past it, the oldest
#: output is dropped (its result holds the rest, and says so: ``truncated``).
MAX_KEPT_BYTES = 64 << 20

#: How often a command whose stream is quiet checks that its session still
#: runs: a session whose node is lost without closing the connection would
#: otherwise leave the command waiting for ever.
QUIET_CHECK_SECONDS = 10.0

#: One try of a write to a command's stdin. The sandbox answers a write the
#: command is not reading after ten seconds, so a try that takes longer than
#: this did not reach it, and is sent again.
STDIN_SECONDS = 30.0

#: Signals with the same effect sent twice: SIGHUP, SIGKILL, SIGTERM, SIGCONT, SIGSTOP (Linux numbers).
REPEATABLE_SIGNALS = frozenset({1, 9, 15, 18, 19})

#: A terminal's size, and a signal: small calls, answered at once.
CONTROL_SECONDS = 10.0

#: Stdin goes to the sandbox this much a call (it takes at most 1 MiB).
STDIN_CHUNK_BYTES = 256 << 10

T = TypeVar("T")

#: Codes the sandbox itself answers with: the call reached it, so the session
#: is alive and the error is the caller's to handle.
ANSWERED = frozenset(
    {
        Code.NOT_FOUND,
        Code.INVALID_ARGUMENT,
        Code.ALREADY_EXISTS,
        Code.PERMISSION_DENIED,
        Code.FAILED_PRECONDITION,
        Code.OUT_OF_RANGE,
        Code.RESOURCE_EXHAUSTED,
    }
)

#: Codes for a call that did not reach the sandbox: refused or dropped
#: connections (unavailable), a connection or call that timed out (deadline
#: exceeded), and the agent having no such session yet while it adopts its VMs
#: (an HTTP 404, unimplemented).
_UNREACHED = frozenset({Code.UNAVAILABLE, Code.UNIMPLEMENTED, Code.UNKNOWN, Code.DEADLINE_EXCEEDED})


def reached_the_sandbox(e: BaseException) -> bool:
    return isinstance(e, ConnectError) and e.code in ANSWERED


def cancelled(e: BaseException) -> bool:
    """Whether ``e`` is the caller's own cancel, as connectrpc reports it: a
    ``canceled`` raised from the task's CancelledError. A ``canceled`` the
    server (or a proxy on the way) answers with is an error, not a cancel."""
    return isinstance(e, ConnectError) and e.code == Code.CANCELED and isinstance(e.__cause__, asyncio.CancelledError)


def never_started(e: BaseException, through_proxy: bool = False) -> bool:
    """Whether ``e`` shows that an Execute never reached the sandbox, so a
    command without a name can be sent again without running twice: the
    node answered with an HTTP error itself (no such session yet, a 404, or
    its guest unreachable, a 502/503), or the connection was refused. A
    stream that broke, or a call that timed out, may have started it.

    ``through_proxy``: the call went through the data proxy. A 502/503 may
    then be a proxy's, for a call it had already passed on and lost the
    answer to, so only a 404 (no such session) shows it never arrived."""
    if not isinstance(e, ConnectError):
        return isinstance(e, ConnectionRefusedError)
    if e.code == Code.UNIMPLEMENTED:
        return True
    if e.code != Code.UNAVAILABLE:
        return False
    # connectrpc raises an HTTP error answer as is, and a transport failure
    # from what caused it.
    cause = e.__cause__
    if isinstance(cause, ConnectionRefusedError) or "connection refused" in str(cause).lower():
        return True
    return cause is None and not through_proxy


def unreached(e: BaseException) -> bool:
    """Whether ``e`` is a failure to reach the sandbox, rather than its answer."""
    if isinstance(e, ConnectError):
        return e.code in _UNREACHED
    return isinstance(e, (OSError, ConnectionError, asyncio.TimeoutError))


class SessionGone(ConnectionError):
    """A command's stream was quiet, and its session had ended."""


class ProcessUnsupported(SandboxProcessError):
    """The sandbox cannot give a command what was asked for it: its node runs
    a version from before commands had a stdin or a terminal."""


class InputClosed(SandboxProcessError):
    """The command no longer takes input: it closed its stdin, or has ended."""


@dataclass(frozen=True)
class CommandResult:
    """Result of a finished command from :meth:`Sandbox.run` or :meth:`Process.wait`."""

    #: Shell command line that ran.
    command: str
    #: Process exit status (``0`` on success).
    exit_code: int
    #: Captured standard output, decoded as UTF-8 (invalid bytes replaced).
    stdout: str
    #: Captured standard error, decoded as UTF-8 (invalid bytes replaced).
    stderr: str
    #: Command wall-clock duration in seconds.
    duration: float
    #: Termination reason reported by the sandbox, if any (for example a timeout or signal).
    reason: str = ""
    #: ``True`` if the command was stopped for exceeding its ``timeout``.
    timed_out: bool = False
    #: ``True`` if output was truncated (at most 64 MiB of the tail is kept per stream).
    truncated: bool = False

    @property
    def ok(self) -> bool:
        """``True`` if ``exit_code == 0``."""
        return self.exit_code == 0


@dataclass(frozen=True)
class Tty:
    """Terminal configuration for :meth:`Sandbox.start` (``tty=Tty(rows, cols)``).

    Attaches a pseudo-terminal to stdin, stdout, and stderr so shells show
    prompts and job control, interactive tools use color and cursor controls,
    and ``p.stdin.write(b"\\x03")`` sends Ctrl-C. Output is merged into
    ``p.stdout``.
    """

    #: Terminal height in rows (1 to 65535).
    rows: int = 24
    #: Terminal width in columns (1 to 65535).
    cols: int = 80
    #: Value for ``TERM`` if not set in ``env``; empty defaults to ``xterm-256color``.
    term: str = ""

    def __post_init__(self) -> None:
        _terminal_size(self.rows, self.cols)


def _terminal_size(rows: int, cols: int) -> None:
    if not (1 <= rows <= 65535 and 1 <= cols <= 65535):
        raise SandboxUsageError(f"a terminal of {rows} rows by {cols} columns: both must be between 1 and 65535")


class Output:
    """One stream of a command's output (``p.stdout``, ``p.stderr``), kept once.

    ``async for line in p.stdout`` yields its lines, as bytes, as they come,
    of any length; ``async for chunk in p.stdout.chunks()`` yields it as it
    comes, whatever it is (what a terminal prints is not lines);
    ``await p.stdout.read()`` the rest of it once the command has ended. At
    most :data:`MAX_KEPT_BYTES` is kept: a reader that falls further behind
    than that skips what was dropped.
    """

    def __init__(self) -> None:
        self._buf = bytearray()
        #: Bytes dropped from the front, past MAX_KEPT_BYTES.
        self._dropped = 0
        self._eof = False
        self._changed = asyncio.Event()
        self._pos = 0  # this reader's position, in bytes since the start

    def _feed(self, data: bytes) -> None:
        self._buf += data
        over = len(self._buf) - MAX_KEPT_BYTES
        if over > 0:
            del self._buf[:over]
            self._dropped += over
        self._changed.set()

    def _end(self) -> None:
        self._eof = True
        self._changed.set()

    def _skip(self, n: int) -> None:
        """``n`` bytes that follow what was fed are not coming: the sandbox
        no longer keeps them. What follows them is fed next."""
        self._dropped += len(self._buf) + n
        self._buf.clear()
        self._changed.set()

    @property
    def truncated(self) -> bool:
        """Whether output was dropped past :data:`MAX_KEPT_BYTES`."""
        return self._dropped > 0

    def _kept(self) -> bytes:
        return bytes(self._buf)

    async def _more(self) -> bool:
        """Waits for output past this reader's position; False at the end."""
        while self._pos >= self._dropped + len(self._buf):
            if self._eof:
                return False
            self._changed.clear()
            await self._changed.wait()
        return True

    async def readline(self) -> bytes:
        """The next line, its newline included; b"" at the end."""
        while True:
            self._pos = max(self._pos, self._dropped)
            at = self._pos - self._dropped
            nl = self._buf.find(b"\n", at)
            if nl >= 0:
                self._pos += nl + 1 - at
                return bytes(self._buf[at : nl + 1])
            if self._eof:
                rest = bytes(self._buf[at:])
                self._pos += len(rest)
                return rest
            self._changed.clear()
            await self._changed.wait()

    async def read(self) -> bytes:
        """Everything from this reader's position, once the command has ended."""
        while not self._eof:
            self._changed.clear()
            await self._changed.wait()
        self._pos = max(self._pos, self._dropped)
        rest = bytes(self._buf[self._pos - self._dropped :])
        self._pos += len(rest)
        return rest

    def __aiter__(self) -> AsyncIterator[bytes]:
        return self

    async def __anext__(self) -> bytes:
        line = await self.readline()
        if not line:
            raise StopAsyncIteration
        return line

    async def chunks(self) -> AsyncIterator[bytes]:
        """The output as it comes: each time there is more, all of it, until
        the command ends. For output that is not lines, such as a terminal's."""
        while await self._more():
            self._pos = max(self._pos, self._dropped)
            data = bytes(self._buf[self._pos - self._dropped :])
            self._pos += len(data)
            yield data


class Input:
    """A command's stdin (``p.stdin``): written to, and ended by leaving its block.

    ``await p.stdin.write(data)`` writes ``data`` (``str`` as UTF-8). Writes
    go in the order they are awaited. One whose answer was lost on the way is
    sent again, and the sandbox writes only what it had not: nothing is typed
    twice.

    ``async with p.stdin as stdin:`` ends the input when the block is left,
    whether or not it raised. On a pipe (``stdin=True``) the command then
    reads end of file. On a terminal (``tty=``), which stays open, its
    end-of-file character is typed, as Ctrl-D is at one: a command reading
    lines takes it, at the start of a line, as the end of its input, and a
    shell at its prompt exits. To hang up on a command instead, as closing a
    terminal's window does, ``await p.signal(signal.SIGHUP)``.

    A command that is not reading its stdin takes only what its pipe or
    terminal holds. After ten seconds in which it took nothing, a write raises
    :class:`SandboxProcessError`; what it had not taken of that write is kept, and
    goes first with the next one. A command that has closed its stdin, or
    ended, raises :class:`SandboxProcessError` too, and nothing is kept.

    The input is ended once: writing after it raises, and leaving a second
    block does nothing.
    """

    def __init__(self, process: Process) -> None:
        self._process = process

    async def write(self, data: Union[bytes, str]) -> None:
        """Writes ``data`` to the command's stdin."""
        await self._process._write(data.encode() if isinstance(data, str) else bytes(data), eof=False)

    async def __aenter__(self) -> Input:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if exc_type is not None and issubclass(exc_type, asyncio.CancelledError):
            # Cancelled: its caller is leaving, not waiting on another call.
            return
        try:
            await self._process._write(b"", eof=True)
        except InputClosed:
            # It closed its stdin, or ended: there is no input left to end.
            pass
        except Exception:
            # The block's own error says more than failing to end the input
            # of a command that, likely, is the reason for it.
            if exc_type is None:
                raise


class Process:
    """A running command returned by :meth:`Sandbox.start` or :meth:`Sandbox.process`.

    Stream lines with ``async for line in p.stdout`` (or ``p.stderr``) as
    ``bytes``, or stream raw chunks with ``async for chunk in p.stdout.chunks()``.
    Call ``await p.wait()`` to wait for exit and obtain a :class:`CommandResult`
    (retaining up to 64 MiB of the tail per stream).

    Commands started with ``stdin=True`` or ``tty=`` support writing via
    :attr:`stdin`; terminal commands support :meth:`resize`; any started command
    supports :meth:`signal`.
    """

    def __init__(self, command: str = "", *, timeout: Optional[float] = None, hint: str = "") -> None:
        #: Command line string (empty when attached via :meth:`Sandbox.process`).
        self.command = command
        #: Standard output stream (and merged terminal output when ``tty=`` is set).
        self.stdout = Output()
        #: Standard error stream.
        self.stderr = Output()
        #: Exit code once the process exits, or ``None`` while running or if ended abnormally.
        self.exit_code: Optional[int] = None
        self._timeout = timeout
        self._hint = hint
        self._reason = ""
        self._runtime_ms = 0
        self._abnormal = False
        #: Why the stream failed, when it did: the call's error.
        self._error: Optional[BaseException] = None
        self._done = asyncio.Event()
        #: The task feeding it, cancelled with ``_stop``.
        self._task: Optional[asyncio.Task] = None
        #: Turns an abnormal end into the error to raise (the session's own
        #: end, when that is why); set by the Sandbox that started it.
        self._explain: Optional[Callable[[BaseException], Awaitable[BaseException]]] = None
        #: The client it runs through and its name there, for the calls that
        #: name it (stdin, its terminal's size, a signal); set by that client.
        self._client: Optional[SandboxClient] = None
        self._execution_id = ""
        self._has_stdin = False
        self._has_tty = False
        #: Bytes of stdin the sandbox has taken, and what was written here
        #: that it has not taken yet. One write at a time: a write says where
        #: it starts, so they go in order.
        self._sent = 0
        self._unsent = b""
        #: Whether its input was ended (and the sandbox said so).
        self._input_ended = False
        self._writing = asyncio.Lock()
        self._resizing = asyncio.Lock()
        self._stdin = Input(self)
        #: Set once the sandbox has the command (it says so first): what
        #: names it waits for that, so it is not sent ahead of the command.
        self._started = asyncio.Event()
        #: The sandbox ignored the stdin or terminal asked for it.
        self._unsupported = False

    def _feed(self, kind: str, data: bytes) -> None:
        (self.stdout if kind == "stdout" else self.stderr)._feed(data)

    def _finish(
        self,
        code: int,
        reason: str = "",
        runtime_ms: int = 0,
        abnormal: bool = False,
        error: Optional[BaseException] = None,
    ) -> None:
        if self._done.is_set():
            return
        self.exit_code = None if abnormal else code
        self._reason, self._runtime_ms, self._abnormal, self._error = reason, runtime_ms, abnormal, error
        self.stdout._end()
        self.stderr._end()
        self._done.set()

    def _named(self, what: str) -> SandboxClient:
        if self._client is None or not self._execution_id:
            raise SandboxUsageError(
                f"{what} needs a command started with sandbox.start: one run with sandbox.run "
                "has no name for the sandbox to find it by"
            )
        return self._client

    @property
    def id(self) -> str:
        """Command identifier inside the sandbox, used by :meth:`Sandbox.process` to reattach."""
        return self._execution_id

    async def _until_started(self, what: str) -> SandboxClient:
        """The client to name it through, once the sandbox has the command."""
        client = self._named(what)
        if not self._started.is_set():
            waits = [asyncio.ensure_future(self._started.wait()), asyncio.ensure_future(self._done.wait())]
            try:
                await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for w in waits:
                    w.cancel()
        if not self._started.is_set():
            if self._unsupported:
                raise ProcessUnsupported(self._reason)
            raise SandboxProcessError(f"{what}: the command did not start: {self._reason or 'no reason given'}")
        return client

    async def _failed(self, what: str, e: ConnectError) -> BaseException:
        """The error for a call about the command that failed with ``e``."""
        if cancelled(e):
            return asyncio.CancelledError()
        err = SandboxProcessError(f"{what} failed: {e}")
        if not reached_the_sandbox(e) and self._explain is not None:
            return await self._explain(err)
        return err

    @property
    def stdin(self) -> Input:
        """Writable stdin handle for commands started with ``stdin=True`` or ``tty=``.

        Use ``async with p.stdin as stdin:`` to close stdin (EOF) when the block
        exits::

            p = await sb.start("python3 -", stdin=True)
            async with p.stdin as stdin:
                await stdin.write("print(6 * 7)\\n")
            print((await p.wait()).stdout)

        Call ``await p.stdin.write(...)`` directly to send input without closing
        stdin (for example, typing into an interactive shell). Raises
        :class:`SandboxUsageError` if the command has no stdin.
        """
        if not self._has_stdin:
            raise SandboxUsageError("the command has no stdin: start it with stdin=True or tty=sandbox.Tty(...)")
        self._named("writing to a command")
        return self._stdin

    async def _write(self, data: bytes, eof: bool, *, patient: bool = False) -> None:
        """Writes ``data`` to its stdin and, with ``eof``, ends its input.
        ``patient`` waits for a command that is not reading for as long as it
        runs, rather than ten seconds."""
        client = await self._until_started("writing to a command")
        async with self._writing:
            if self._input_ended:
                if data:
                    raise InputClosed("the command's input was ended: nothing more can be written to it")
                return
            if self._unsent and data:
                # What an earlier write left goes first. If the command still
                # takes none of it, this write's data is not kept as well.
                await self._flush(client, False, patient)
            self._unsent += data
            await self._flush(client, eof, patient)

    async def _flush(self, client: SandboxClient, eof: bool, patient: bool) -> None:
        """Sends what is unsent, a chunk a call, each from where the sandbox
        says its stdin is: what is sent at an offset is always the same
        bytes, so a chunk sent again is written once."""
        while True:
            chunk = self._unsent[:STDIN_CHUNK_BYTES]
            last = len(chunk) == len(self._unsent)
            try:
                reached = await client.write_stdin(self._execution_id, self._sent, chunk, eof=eof and last)
            except ConnectError as e:
                if e.code == Code.FAILED_PRECONDITION:
                    # It closed its stdin, or ended: nothing will take the rest.
                    self._unsent = b""
                    raise InputClosed(f"the command no longer takes input: {e.message}") from e
                raise await self._failed("writing to the command's stdin", e) from e
            took = max(reached - self._sent, 0)
            self._unsent = self._unsent[took:]
            self._sent = max(self._sent, reached)
            if not self._unsent:
                # The sandbox ends the input only once it has all of it.
                self._input_ended = self._input_ended or eof
                return
            if took:
                continue
            if self._done.is_set():
                self._unsent = b""
                raise InputClosed("the command ended before it read all of its input")
            if not patient:
                raise SandboxProcessError(
                    f"the command is not reading its stdin: {len(self._unsent)} bytes written to it are waiting, "
                    "and go first with the next write"
                )

    async def resize(self, rows: int, cols: int) -> None:
        """Resize the command's terminal to ``rows`` by ``cols`` (each 1 to 65535).

        Raises :class:`SandboxUsageError` if the command was not started with ``tty=``.
        """
        _terminal_size(rows, cols)
        client = await self._until_started("resizing a terminal")
        if not self._has_tty:
            raise SandboxUsageError("the command has no terminal: start it with tty=sandbox.Tty(...)")
        # One at a time, in the order they were asked: the last one stands.
        async with self._resizing:
            try:
                await client.resize_tty(self._execution_id, rows, cols)
            except ConnectError as e:
                raise await self._failed("resizing the command's terminal", e) from e

    async def signal(self, signal: int) -> None:
        """Send POSIX ``signal`` (for example ``signal.SIGINT`` or ``signal.SIGTERM``) to the command and its children.

        Repeatable signals (``SIGHUP``, ``SIGKILL``, ``SIGTERM``, ``SIGCONT``,
        ``SIGSTOP``) are retried on transient connection errors; other signals
        are sent once.
        """
        client = await self._until_started("signalling a command")
        try:
            await client.signal_execution(self._execution_id, int(signal))
        except ConnectError as e:
            raise await self._failed("signalling the command", e) from e

    def _stop(self, reason: str) -> None:
        """Stops feeding it, and ends it abnormally, with ``reason``."""
        if self._task is not None:
            self._task.cancel()
        self._finish(-1, reason, abnormal=True)

    def _timed_out(self) -> bool:
        # Only a timeout this command was given: the sandbox stopped it for a
        # timeout (it says so) once it had run that long. The sandbox's own
        # cap on any command, below it, is a failure with its reason; a
        # command that fails by itself near its timeout is a failure too.
        if self._timeout is None:
            return False
        reason = self._reason.lower()
        said = "timeout" in reason or "timed out" in reason or "deadline" in reason
        return said and self._runtime_ms >= self._timeout * 1000 - 100

    async def wait(self, *, check: bool = True) -> CommandResult:
        """Wait for the command to exit and return its :class:`CommandResult`.

        With ``check=True`` (default), a nonzero exit raises
        :class:`SandboxCommandFailed` and exceeding ``timeout`` raises
        :class:`SandboxCommandTimedOut` (both carry ``.result``). If the
        command's stream breaks, raises :class:`SandboxProcessError` (or
        :class:`SandboxSessionEnded` if the sandbox ended).
        """
        await self._done.wait()
        if self._abnormal or self.exit_code is None:
            err = SandboxProcessError(self._reason or "the command ended without an exit code")
            cause = self._error
            if cause is not None and cancelled(cause):
                raise asyncio.CancelledError from cause
            # The sandbox answered (a bad cwd, say): that is why, at once.
            if cause is not None and reached_the_sandbox(cause):
                raise err from cause
            if self._explain is not None:
                explained = await self._explain(err)
                if explained is not err:
                    raise explained from err
            raise err
        result = CommandResult(
            command=self.command,
            exit_code=self.exit_code,
            stdout=self.stdout._kept().decode(errors="replace"),
            stderr=self.stderr._kept().decode(errors="replace"),
            duration=self._runtime_ms / 1000,
            reason=self._reason,
            timed_out=self.exit_code != 0 and self._timed_out(),
            truncated=self.stdout.truncated or self.stderr.truncated,
        )
        if check and result.timed_out:
            raise SandboxCommandTimedOut(_failure(result, f"ran past its timeout of {self._timeout:g}s"), result)
        if check and not result.ok:
            raise SandboxCommandFailed(_failure(result, f"exited with code {result.exit_code}", self._hint), result)
        return result


def _failure(result: CommandResult, what: str, hint: str = "") -> str:
    """The message for a failed command: what happened, the end of its output, and a hint."""
    # The end of it only: a command's output may be very large.
    out = result.stderr[-(64 << 10) :].strip() or result.stdout[-(64 << 10) :].strip()
    tail = out.splitlines()[-20:]
    msg = f"sandbox command {what}: {result.command}"
    if result.reason:
        msg += f" ({result.reason})"
    if tail:
        msg += "\n" + "\n".join("  " + line for line in tail)
    if hint:
        msg += "\n" + hint
    return msg


def codec_kwargs() -> Dict[str, Any]:
    """Client arguments that marshal google.protobuf messages, which the
    generated sandbox messages are. connectrpc 0.11 made protobuf-py its
    default codec (a google.protobuf message then fails with ``to_binary``)
    and added ``connectrpc.compat`` for the old one; before 0.11 it is the
    default and there is no ``compat``. flyte allows connectrpc up to 0.11."""
    try:
        from connectrpc.compat import google_protobuf_binary_codec  # noqa: PLC0415  (0.11+ only)
    except ImportError:
        return {}
    return {"codec": google_protobuf_binary_codec()}


class SandboxClient:
    """A connection to one session's ``sandbox-server``.

    ``ended(grace)`` says why the session has ended, or None while it runs
    (waiting up to ``grace`` seconds for an end to arrive); with it, calls
    retry a session that is running but not answering. Without it, they don't.
    """

    def __init__(
        self,
        endpoint: str,
        *,
        ended: Optional[Callable[[float], Awaitable[Optional[str]]]] = None,
        reconnect_seconds: float = RECONNECT_SECONDS,
        auth: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.endpoint = endpoint
        # `auth`: the interceptors (the caller's Union credentials) and HTTP
        # client for a session reached through the data proxy.
        kw = {**codec_kwargs(), **(auth or {})}
        # Latency-bound: no compression either way (a gzipped answer costs the
        # session's own vCPU).
        self._rpc = SandboxServiceClient(endpoint, send_compression=None, accept_compression=(), **kw)
        # What the node answers itself at the same address: the session's disk.
        self._session = SessionServiceClient(endpoint, send_compression=None, accept_compression=(), **kw)
        # Through the data proxy a failure is less often proof that a call
        # never arrived: see never_started.
        self._through_proxy = bool(auth)
        self._client_id = uuid.uuid4().hex
        # The commands this client feeds, ended when it closes.
        self._procs: set[Process] = set()
        self._ended = ended
        self._reconnect_seconds = reconnect_seconds

    async def _may_retry(self, e: BaseException, since: float) -> bool:
        """Whether to try again after ``e``: it did not reach the sandbox, the
        session still runs, and it has not been answering for too long."""
        if self._ended is None or not unreached(e):
            return False
        if time.monotonic() - since > self._reconnect_seconds:
            return False
        return await self._ended(0.0) is None

    async def _call(self, op: Callable[[], Awaitable[T]]) -> T:
        """``op()``, retried while the session runs but does not answer. Every
        call it is used for has the same effect when repeated."""
        since: Optional[float] = None
        delay = 0.1
        while True:
            try:
                return await op()
            except Exception as e:
                since = since if since is not None else time.monotonic()
                if not await self._may_retry(e, since):
                    raise
            await asyncio.sleep(delay)
            delay = min(delay * 2, 1.0)

    async def health(self) -> None:
        await self._call(lambda: self._rpc.health(pb.HealthRequest(), timeout_ms=_ms(10)))

    async def close_session(self, grace_s: float) -> Any:
        """Closes the session gracefully (``CloseSession``): its commands are
        stopped, SIGTERM first, and its disk synced. Safe to repeat."""
        req = pb.CloseSessionRequest(grace_s=grace_s)
        return await self._call(lambda: self._rpc.close_session(req, timeout_ms=_ms(grace_s + CALL_SECONDS)))

    async def close(self) -> None:
        """Closes the connection: the commands it feeds end, abnormally."""
        for p in list(self._procs):
            p._stop("the session was closed")
        await self._rpc.close()
        await self._session.close()

    # The node's calls about the session's disk and memory: one try each (not
    # every one has the same effect twice), with a deadline past what the node
    # itself allows them.

    async def commit_session(self) -> Any:
        """Commits the session's disk (the node freezes it meanwhile)."""
        return await self._session.commit_session(pb.CommitSessionRequest(), timeout_ms=_ms(300))

    async def commit_mount(self, mount_path: str) -> Any:
        """Commits the read-write volume the session mounts at ``mount_path``
        (the node freezes it meanwhile). Its answer's ``volume_json`` is the
        new version."""
        req = pb.CommitMountRequest(mount_path=mount_path)
        # As long as the node may take: its bound on a commit is 15 minutes.
        return await self._session.commit_mount(req, timeout_ms=_ms(900))

    async def list_mounts(self) -> Any:
        """The volumes the session mounts (``mounts``: path, read_only,
        volume_json)."""
        return await self._call(lambda: self._session.list_mounts(pb.ListMountsRequest(), timeout_ms=_ms(30)))

    async def commit_for_fork(self) -> Any:
        """Commits the session's disk with every volume it mounts, at one
        instant, for a fork to start on (``volume``, ``mounts_owner``)."""
        return await self._session.commit_for_fork(pb.CommitForForkRequest(), timeout_ms=_ms(900))

    async def close_and_fork(self, grace_s: float) -> Any:
        """Closes the session, as :meth:`close_session`, and commits its disk."""
        req = pb.CloseAndForkRequest(grace_s=grace_s)
        return await self._session.close_and_fork(req, timeout_ms=_ms(grace_s + 300))

    def snapshot_session(self) -> AsyncIterator[Any]:
        """Snapshots the session: its disk with its VM's memory and state, taken
        at one instant (the VM paused meanwhile). Streams two events: ``taken``
        once the VM runs on, then ``committed``; a failure is the stream's
        error. The node goes on to commit it whether or not this stays."""
        return self._session.snapshot_session(pb.SnapshotSessionRequest(), timeout_ms=_ms(600))

    async def suspend_session(self, keep_s: float) -> Any:
        """Snapshots the session, as :meth:`snapshot_session`, and leaves its VM
        paused; it ends unless resumed within ``keep_s``."""
        req = pb.SuspendSessionRequest(keep_s=keep_s)
        return await self._session.suspend_session(req, timeout_ms=_ms(600))

    def suspend_session_stream(self, keep_s: float) -> AsyncIterator[Any]:
        """Suspends the session as :meth:`suspend_session` does, streaming
        :meth:`snapshot_session`'s two events: ``taken`` once its VM is paused
        (it is suspended), then ``committed``. The node goes on to commit it
        whether or not this stays."""
        return self._session.suspend_session_stream(pb.SuspendSessionRequest(keep_s=keep_s), timeout_ms=_ms(600))

    async def get_session_snapshot(self, generation: int) -> Any:
        """The snapshot the node took of the session at ``generation`` (from a
        ``taken`` event), once committed: for a caller whose stream ended
        before ``committed``. UNAVAILABLE while it is being committed."""
        req = pb.GetSessionSnapshotRequest(generation=generation)
        return await self._session.get_session_snapshot(req, timeout_ms=_ms(CALL_SECONDS))

    async def resume_session(self) -> Any:
        """Runs a suspended session on, where it was paused."""
        return await self._session.resume_session(pb.ResumeSessionRequest(), timeout_ms=_ms(CALL_SECONDS))

    async def run(
        self,
        command: str,
        *,
        env: Optional[dict[str, str]] = None,
        cwd: Optional[str] = None,
        timeout_s: Optional[float] = None,
        hint: str = "",
        attach: bool = False,
        stdin: bool = False,
        tty: Optional[Tty] = None,
        execution_id: Optional[str] = None,
    ) -> Process:
        """Starts a shell command line; returns at once with its :class:`Process`.
        ``hint`` goes in the error if it fails. ``attach`` names it, so the
        sandbox keeps it when its caller goes away and a broken stream attaches
        to it again; without, it streams with backpressure and the sandbox
        kills it when its caller hangs up. ``stdin`` gives it a stdin to write
        to and ``tty`` a terminal to run on; either names it, as ``attach``
        does: the writes name the command they are for. ``execution_id`` is
        that name, chosen by the caller (a new random one by default); it
        names the command whatever else is asked."""
        attach = attach or stdin or tty is not None or bool(execution_id)
        req = pb.ExecuteRequest(
            input=command.encode(),
            env=env or {},
            client_id=self._client_id,
            parent_request_id=uuid.uuid4().hex,
            script_type=pb.SCRIPT_TYPE_SHELL,
            working_dir=cwd or WORK_DIR,
            stream_stdout=True,
            stream_stderr=True,
            timeout_s=timeout_s or 0.0,
            execution_id=(execution_id or uuid.uuid4().hex) if attach else "",
        )
        req.stdin = stdin
        if tty is not None:
            req.tty.CopyFrom(pb.Tty(rows=tty.rows, cols=tty.cols, term=tty.term))
        proc = Process(command, timeout=timeout_s, hint=hint)
        proc._client, proc._execution_id = self, req.execution_id
        proc._has_stdin, proc._has_tty = stdin or tty is not None, tty is not None
        proc._task = asyncio.create_task(self._pump(req, proc))
        self._procs.add(proc)
        proc._task.add_done_callback(lambda _: self._procs.discard(proc))
        return proc

    async def attach(
        self,
        execution_id: str,
        *,
        explain: Optional[Callable[[BaseException], Awaitable[BaseException]]] = None,
    ) -> Process:
        """The :class:`Process` of a command another client started (by its
        :attr:`Process.id`), to carry on with: its output from the earliest
        the sandbox still keeps, and its stdin from where it is. Raises
        :class:`SandboxProcessError` if the sandbox has no such command (it ended
        more than ten minutes ago, or never was)."""
        req = pb.ExecuteRequest(client_id=self._client_id, execution_id=execution_id)
        req.attach_only = True
        proc = Process()
        proc._client, proc._execution_id, proc._explain = self, execution_id, explain
        proc._task = asyncio.create_task(self._pump(req, proc))
        self._procs.add(proc)
        proc._task.add_done_callback(lambda _: self._procs.discard(proc))
        try:
            await proc._until_started("attaching to a command")
        except ProcessUnsupported:
            raise
        except SandboxProcessError:
            await proc.wait()  # raises why, as the session's end when that is it
            raise
        return proc

    async def _pump(self, req: Any, proc: Process) -> None:
        """Feeds the Execute stream into the Process, attaching again (from the
        output it has) when the stream breaks and the session still runs."""
        received = {"stdout": 0, "stderr": 0}
        attachable = False
        # Whether the sandbox took the command (it says so first): one it
        # didn't take can be sent again; one it took, only attached to.
        taken = False
        # When the stream last attached: a break after a stable attach starts
        # a reconnect window anew, however long ago the last one began.
        attached_at: Optional[float] = None
        since: Optional[float] = None
        delay = 0.1
        # Output the sandbox dropped while this was away is skipped, and it
        # says where the stream starts, rather than refusing to attach.
        req.skip_dropped = True
        try:
            while True:
                req.stdout_offset, req.stderr_offset = received["stdout"], received["stderr"]
                try:
                    async for msg in self._watched(self._rpc.execute(req)):
                        kind = msg.WhichOneof("result")
                        if kind == "session_info":
                            info = msg.session_info
                            attachable = info.attachable and bool(req.execution_id)
                            for stream in ("stdout", "stderr"):
                                at = getattr(info, stream + "_offset")
                                if at > received[stream]:
                                    getattr(proc, stream)._skip(at - received[stream])
                                    received[stream] = at
                            if not req.attach_only and proc._has_stdin and not (info.stdin or info.tty):
                                # It runs, with neither: nothing can be written to it.
                                proc._unsupported = True
                                proc._finish(
                                    -1,
                                    "this sandbox cannot give a command a stdin or a terminal: its node runs a "
                                    "version from before they existed (the command was started without one)",
                                    abnormal=True,
                                )
                                return
                            if req.attach_only and not taken and info.protocol < 1:
                                # A sandbox from before commands could be found
                                # again ignores attach_only: what answers is a
                                # command it just started, not the one asked for.
                                proc._unsupported = True
                                proc._finish(
                                    -1,
                                    "this sandbox cannot find a command again: its node runs a version from "
                                    "before that existed",
                                    abnormal=True,
                                )
                                return
                            if req.attach_only and not taken:
                                # Another client's command: what it was
                                # started with, and where its stdin is.
                                proc._has_stdin, proc._has_tty = info.stdin or info.tty, info.tty
                                proc._sent = info.stdin_offset
                            taken = True
                            attached_at = time.monotonic()
                            proc._started.set()
                        elif kind in received:
                            # Output: the session is answering again.
                            since, delay = None, 0.1
                            data = getattr(msg, kind)
                            received[kind] += len(data)
                            proc._feed(kind, data)
                        elif kind == "termination":
                            t = msg.termination
                            proc._finish(t.exit_code, t.reason, t.runtime_ms)
                            return
                    err: BaseException = ConnectionError("the stream ended before the command did")
                except asyncio.CancelledError:
                    raise
                except Exception as e:  # the server reports start failures as a stream error
                    err = e
                if attached_at is not None and time.monotonic() - attached_at >= STABLE_ATTACH_SECONDS:
                    since, delay = None, 0.1
                attached_at = None
                since = since if since is not None else time.monotonic()
                # A command the sandbox took and can't attach to would run
                # again; so would one without a name it may have got.
                again = attachable if taken else bool(req.execution_id) or never_started(err, self._through_proxy)
                if not again or not await self._may_retry(err, since):
                    code = getattr(getattr(err, "code", None), "name", None)
                    proc._finish(-1, f"{code + ': ' if code else ''}{err}", abnormal=True, error=err)
                    return
                await asyncio.sleep(delay)
                delay = min(delay * 2, 1.0)
        except asyncio.CancelledError:
            proc._finish(-1, "the session was closed", abnormal=True)
            raise
        finally:
            proc._finish(-1, "the stream ended before the command did (the session may have stopped)", abnormal=True)

    async def _watched(self, stream: AsyncIterator[T]) -> AsyncIterator[T]:
        """``stream``'s messages; while it is quiet, the session is checked
        every :data:`QUIET_CHECK_SECONDS`, and once it has ended the stream
        fails with :class:`SessionGone`."""
        it = stream.__aiter__()
        nxt: Optional[asyncio.Future] = None
        try:
            while True:
                if nxt is None:
                    nxt = asyncio.ensure_future(it.__anext__())
                done, _ = await asyncio.wait({nxt}, timeout=QUIET_CHECK_SECONDS)
                if not done:
                    why = await self._ended(0.0) if self._ended is not None else None
                    if why is not None:
                        raise SessionGone(f"the session ended while the command ran: {why}")
                    continue
                fut, nxt = nxt, None
                try:
                    msg = fut.result()
                except StopAsyncIteration:
                    return
                yield msg
        finally:
            if nxt is not None:
                nxt.cancel()
                await asyncio.gather(nxt, return_exceptions=True)
            close = getattr(it, "aclose", None)
            if close is not None:
                await close()

    async def write_stdin(self, execution_id: str, offset: int, data: bytes, *, eof: bool = False) -> int:
        """Writes ``data``, which starts at ``offset`` of what its caller has
        sent, to a command's stdin; how much the sandbox has taken in all.
        Repeated, it writes nothing twice."""
        req = pb.WriteStdinRequest(execution_id=execution_id, offset=offset, data=data, eof=eof)
        return (await self._call(lambda: self._rpc.write_stdin(req, timeout_ms=_ms(STDIN_SECONDS)))).offset

    async def resize_tty(self, execution_id: str, rows: int, cols: int) -> None:
        req = pb.ResizeTtyRequest(execution_id=execution_id, rows=rows, cols=cols)
        await self._call(lambda: self._rpc.resize_tty(req, timeout_ms=_ms(CONTROL_SECONDS)))

    async def signal_execution(self, execution_id: str, signal: int) -> None:
        req = pb.SignalExecutionRequest(execution_id=execution_id, signal=signal)

        def send() -> Awaitable[Any]:
            return self._rpc.signal_execution(req, timeout_ms=_ms(CONTROL_SECONDS))

        # A signal that stops, kills or continues a command does the same sent
        # twice, so it is sent again when the sandbox did not answer. Any
        # other is sent once: delivered twice, it is two signals.
        await (self._call(send) if signal in REPEATABLE_SIGNALS else send())

    async def put_bytes(self, path: str, data: bytes, *, mode: int = 0o644, overwrite: bool = True) -> int:
        """Writes ``data`` to ``path``; the sandbox creates its parents."""
        if len(data) > MAX_TRANSFER_BYTES:
            raise SandboxUsageError(
                f"{path}: {len(data)} bytes is more than one call moves ({MAX_TRANSFER_BYTES} bytes)"
            )
        req = pb.PutBytesRequest(target_path=path, data=data, mode=mode, overwrite=overwrite)

        def put() -> Awaitable[Any]:
            return self._rpc.put_bytes(req, timeout_ms=_ms(TRANSFER_SECONDS))

        # Without overwrite, a write repeated after one that landed would fail.
        resp = await (self._call(put) if overwrite else put())
        return resp.bytes_written

    async def get_bytes(self, path: str, *, max_bytes: int = 0) -> bytes:
        req = pb.GetBytesRequest(source_path=path, max_bytes=max_bytes)
        return (await self._call(lambda: self._rpc.get_bytes(req, timeout_ms=_ms(TRANSFER_SECONDS)))).data

    async def list_dir(self, path: str) -> list[Any]:
        req = pb.ListDirRequest(path=path)
        return list((await self._call(lambda: self._rpc.list_dir(req, timeout_ms=_ms(CALL_SECONDS)))).entries)

    async def stat(self, path: str) -> Any:
        """``FileInfo``; a ``ConnectError`` with code ``NOT_FOUND`` if missing."""
        req = pb.StatRequest(path=path)
        return (await self._call(lambda: self._rpc.stat(req, timeout_ms=_ms(CALL_SECONDS)))).info

    async def make_dir(self, path: str, *, parents: bool = False, mode: int = 0o755) -> None:
        req = pb.MakeDirRequest(path=path, parents=parents, mode=mode)

        def make() -> Awaitable[Any]:
            return self._rpc.make_dir(req, timeout_ms=_ms(CALL_SECONDS))

        # Only `parents` succeeds again once the directory exists.
        await (self._call(make) if parents else make())

    async def remove(self, path: str, *, recursive: bool = False) -> None:
        await self._rpc.remove(pb.RemoveRequest(path=path, recursive=recursive), timeout_ms=_ms(CALL_SECONDS))


def _ms(seconds: float) -> int:
    return int(seconds * 1000)
