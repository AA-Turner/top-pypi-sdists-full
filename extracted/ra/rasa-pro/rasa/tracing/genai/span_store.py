"""Local span history for the Inspector.

The Inspector's span stream is live only, so a page reload, a reconnect or a
server restart loses every span of a conversation. ``SpanHistoryStore`` keeps
the ended spans of each conversation on disk so the Inspector can replay them
for conversations it opens later (sims and evals open
``inspect.html?sender=<conversation_id>`` after the run).

This is a local debugging convenience for Inspector mode, not durable
retention: files are capped in size, pruned by age, and every IO failure is
contained to a log line.

Layout: one append-only JSONL file per conversation under the root directory
(default ``.rasa/inspector/spans`` in the working directory), one
``span_ended`` wire message per line. The file name is a hash of the
conversation id, so user-controlled ids never reach the filesystem as path
components.

Writes run through ``SpanHistoryWriter``: one task on the server loop that
hands each append to the default executor, because Python has no
non-blocking IO for regular files and file IO must not block the loop.

``InMemorySpanHistoryStore`` keeps the same messages in process memory
instead, bounded in bytes, for servers whose span history only needs to
outlive a page reload, not the process (agents Studio's model service starts
as short-lived subprocesses, where files would pile up on a shared disk).
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import hashlib
import json
import os
import re
import threading
import time
from collections import OrderedDict, deque
from datetime import timedelta
from enum import Enum
from pathlib import Path
from typing import (
    Any,
    Callable,
    Deque,
    Dict,
    Iterator,
    List,
    Optional,
    Protocol,
    Set,
    Tuple,
    Union,
)

import structlog

from rasa.constants import RASA_DIR_NAME
from rasa.tracing.genai import semconv

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

structlogger = structlog.get_logger()

DEFAULT_MAX_FILE_BYTES = 50 * 1024 * 1024
DEFAULT_MAX_AGE = timedelta(days=7)
DEFAULT_MAX_PENDING_WRITES = 1000
MAX_REPLAY_SPANS = 500
"""Most span messages one replay returns; the Inspector retains as many spans."""
DEFAULT_MAX_MEMORY_BYTES = 32 * 1024 * 1024
"""Byte budget of the in-memory span history across all conversations."""

SPAN_HISTORY_ENV_VAR = "RASA_INSPECTOR_SPAN_HISTORY"
"""Where the Inspector keeps span history: one of :class:`SpanHistoryMode`."""


class SpanHistoryMode(str, Enum):
    """Where the Inspector keeps span history, set by ``SPAN_HISTORY_ENV_VAR``."""

    OFF = "off"
    DISK = "disk"
    MEMORY = "memory"


def span_history_mode_from_env() -> Optional[SpanHistoryMode]:
    """Return the span history mode the environment selects, ``None`` if unset.

    An empty value counts as unset.

    Raises:
        ValueError: If the variable holds anything but ``off``, ``disk`` or
            ``memory`` (case-insensitive).
    """
    raw_value = os.environ.get(SPAN_HISTORY_ENV_VAR, "").strip().lower()
    if not raw_value:
        return None
    try:
        return SpanHistoryMode(raw_value)
    except ValueError:
        supported = ", ".join(f"'{mode.value}'" for mode in SpanHistoryMode)
        raise ValueError(
            f"{SPAN_HISTORY_ENV_VAR} must be one of {supported}, " f"not '{raw_value}'."
        ) from None


_HISTORY_FILE_SUFFIX = ".jsonl"
_HASH_LENGTH = 32
_HISTORY_FILE_PATTERN = re.compile(rf"[0-9a-f]{{{_HASH_LENGTH}}}\.jsonl")
_OPEN_FLAGS_EXTRA = (
    getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_BINARY", 0)
)
_FILE_MODE = 0o600
_DIR_MODE = 0o700
_WRITER_CLOSE_TIMEOUT_SECONDS = 2.0


def default_span_history_dir() -> Path:
    """Return the default history root, ``.rasa/inspector/spans`` under the cwd."""
    return Path.cwd() / RASA_DIR_NAME / "inspector" / "spans"


class SpanHistory(Protocol):
    """Where ended span messages are kept for replay (disk or memory)."""

    @property
    def key(self) -> str:
        """Identity of the storage; registrations with equal keys share a writer."""
        ...

    def append(self, conversation_id: str, message: Dict[str, Any]) -> None:
        """Keep one ``span_ended`` message; never raises."""
        ...

    def read(
        self, conversation_id: str, limit: int = MAX_REPLAY_SPANS
    ) -> List[Dict[str, Any]]:
        """Return the conversation's newest kept messages, oldest first."""
        ...

    def prune_expired(self, now: Optional[float] = None) -> int:
        """Drop expired history; return how many conversations it removed."""
        ...


def span_history_store_from_config(
    root_dir: Optional[Union[str, Path]] = None,
    max_age_days: Optional[float] = None,
) -> "SpanHistoryStore":
    """Build a store from Inspector channel config values.

    Args:
        root_dir: History directory; ``None`` selects
            :func:`default_span_history_dir`.
        max_age_days: Age in days after which history files are pruned;
            ``None`` selects the 7-day default.

    Returns:
        The configured store. Nothing is created on disk until the first
        append.

    Raises:
        ValueError: If ``root_dir`` is an empty string or ``max_age_days`` is
            not positive.
    """
    if isinstance(root_dir, str) and not root_dir.strip():
        raise ValueError("The span history directory must not be empty.")
    max_age = DEFAULT_MAX_AGE if max_age_days is None else timedelta(days=max_age_days)
    return SpanHistoryStore(
        root_dir if root_dir is not None else default_span_history_dir(),
        max_age=max_age,
    )


class SpanHistoryStore:
    """Per-conversation JSONL files of ended span messages.

    Safe to share between threads and between processes (several Sanic
    workers can serve turns of one conversation): each append is one
    ``O_APPEND`` write under an exclusive advisory lock (``fcntl.flock``; no
    lock on platforms without it).
    """

    def __init__(
        self,
        root_dir: Union[str, Path],
        max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
        max_age: timedelta = DEFAULT_MAX_AGE,
    ) -> None:
        """Create a store rooted at ``root_dir``.

        Args:
            root_dir: Directory holding the history files. Resolved to an
                absolute path now, so a later ``chdir`` does not move it.
            max_file_bytes: A conversation's file stops growing once it
                reaches this size.
            max_age: Files not modified for this long are removed by
                :meth:`prune_expired`.

        Raises:
            ValueError: If ``max_file_bytes`` or ``max_age`` is not positive.
        """
        if max_file_bytes <= 0:
            raise ValueError("max_file_bytes must be positive.")
        if max_age <= timedelta(0):
            raise ValueError("max_age must be positive.")
        self._root_dir = Path(root_dir).expanduser().resolve()
        self._max_file_bytes = max_file_bytes
        self._max_age = max_age
        self._capped_file_names: Set[str] = set()
        self._capped_lock = threading.Lock()

    @property
    def root_dir(self) -> Path:
        """The absolute directory holding the history files."""
        return self._root_dir

    @property
    def key(self) -> str:
        """The root directory: stores of one directory share a writer."""
        return str(self._root_dir)

    def append(self, conversation_id: str, message: Dict[str, Any]) -> None:
        """Append one span message as a line to the conversation's file.

        Never raises: serialization and IO failures are logged and dropped.

        Args:
            conversation_id: The conversation the span belongs to.
            message: A JSON-safe ``span_ended`` wire message.
        """
        path = self._history_path(conversation_id)
        if path is None:
            return
        try:
            line = _encode_line(message)
            self._root_dir.mkdir(parents=True, exist_ok=True, mode=_DIR_MODE)
            self._append_line(path, line)
        except (OSError, TypeError, ValueError) as error:
            structlogger.warning(
                "tracing.genai.span_store.append_failed",
                file_name=path.name,
                error=str(error),
                error_type=type(error).__name__,
            )

    def read(
        self, conversation_id: str, limit: int = MAX_REPLAY_SPANS
    ) -> List[Dict[str, Any]]:
        """Return the conversation's newest persisted span messages in file order.

        A missing file yields an empty list. Incomplete lines (a write in
        progress, or a crash mid-write) and lines that are not span messages
        of this conversation are skipped. Only the last *limit* messages are
        decoded and returned, so a replay stays bounded however long the
        conversation is.

        Args:
            conversation_id: The conversation to read.
            limit: Maximum number of messages to return.

        Returns:
            The persisted ``span_ended`` messages, at most *limit* of them.
        """
        path = self._history_path(conversation_id)
        if path is None:
            return []
        try:
            content = _read_file(path)
        except FileNotFoundError:
            return []
        except OSError as error:
            structlogger.warning(
                "tracing.genai.span_store.read_failed",
                file_name=path.name,
                error=str(error),
                error_type=type(error).__name__,
            )
            return []
        return _parse_last_lines(content, conversation_id, limit)

    def prune_expired(self, now: Optional[float] = None) -> int:
        """Delete history files not modified within ``max_age``.

        Only regular files whose names match the store's own naming scheme
        directly inside the root are considered; symlinks, directories and
        foreign files are left alone.

        Args:
            now: Current epoch seconds; defaults to ``time.time()``.

        Returns:
            The number of files removed.
        """
        cutoff = (time.time() if now is None else now) - self._max_age.total_seconds()
        removed = 0
        try:
            entries = list(os.scandir(self._root_dir))
        except FileNotFoundError:
            return 0
        except OSError as error:
            structlogger.warning(
                "tracing.genai.span_store.prune_failed", error=str(error)
            )
            return 0
        for entry in entries:
            if self._remove_if_expired(entry, cutoff):
                removed += 1
        if removed:
            structlogger.debug(
                "tracing.genai.span_store.pruned", removed_file_count=removed
            )
        return removed

    def _history_path(self, conversation_id: str) -> Optional[Path]:
        """Map a conversation id to its file, refusing anything outside root."""
        file_name = history_file_name(conversation_id)
        path = self._root_dir / file_name
        try:
            resolved_parent = path.resolve().parent
        except (OSError, RuntimeError):
            resolved_parent = None
        if resolved_parent != self._root_dir:
            structlogger.warning(
                "tracing.genai.span_store.path_outside_root", file_name=file_name
            )
            return None
        return path

    def _append_line(self, path: Path, line: bytes) -> None:
        """Write ``line`` to ``path`` unless the file reached its size cap."""
        file_descriptor = os.open(
            path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | _OPEN_FLAGS_EXTRA, _FILE_MODE
        )
        try:
            with _exclusive_lock(file_descriptor):
                if os.fstat(file_descriptor).st_size >= self._max_file_bytes:
                    self._warn_capped_once(path.name)
                    return
                _write_all(file_descriptor, line)
        finally:
            os.close(file_descriptor)

    def _warn_capped_once(self, file_name: str) -> None:
        """Log the size cap once per file and process."""
        with self._capped_lock:
            if file_name in self._capped_file_names:
                return
            self._capped_file_names.add(file_name)
        structlogger.warning(
            "tracing.genai.span_store.file_size_cap_reached",
            file_name=file_name,
            max_file_bytes=self._max_file_bytes,
        )

    @staticmethod
    def _remove_if_expired(entry: "os.DirEntry[str]", cutoff: float) -> bool:
        """Unlink one expired history file; ``True`` when it was removed."""
        if not _HISTORY_FILE_PATTERN.fullmatch(entry.name):
            return False
        try:
            if not entry.is_file(follow_symlinks=False):
                return False
            if entry.stat(follow_symlinks=False).st_mtime >= cutoff:
                return False
            os.unlink(entry.path)
        except OSError as error:
            structlogger.warning(
                "tracing.genai.span_store.prune_file_failed",
                file_name=entry.name,
                error=str(error),
            )
            return False
        return True


class InMemorySpanHistoryStore:
    """Ended span messages per conversation, held in process memory.

    Lives as long as the process: a restart forgets every conversation's
    history. Each conversation keeps its newest ``MAX_REPLAY_SPANS``
    messages. Once all conversations together exceed *max_total_bytes*
    (counted as their encoded JSON size), whole conversations are dropped,
    least recently appended to first; a single conversation larger than the
    budget drops its own oldest messages. Messages are kept encoded, so
    callers can neither mutate them nor share them by reference.

    Safe to share between threads. Not shared between processes: each Sanic
    worker keeps its own history.
    """

    def __init__(self, max_total_bytes: int = DEFAULT_MAX_MEMORY_BYTES) -> None:
        """Create an empty store.

        Args:
            max_total_bytes: Byte budget across all conversations.

        Raises:
            ValueError: If ``max_total_bytes`` is not positive.
        """
        if max_total_bytes <= 0:
            raise ValueError("max_total_bytes must be positive.")
        self._max_total_bytes = max_total_bytes
        self._lines_by_conversation: "OrderedDict[str, Deque[bytes]]" = OrderedDict()
        self._total_bytes = 0
        self._lock = threading.Lock()

    @property
    def key(self) -> str:
        """This store's identity; separate stores never share a writer."""
        return f"memory:{id(self)}"

    @property
    def total_bytes(self) -> int:
        """Encoded size of every message currently kept."""
        return self._total_bytes

    def append(self, conversation_id: str, message: Dict[str, Any]) -> None:
        """Keep one span message, evicting older history beyond the bounds.

        Never raises: a message that cannot be serialized is logged and
        dropped.

        Args:
            conversation_id: The conversation the span belongs to.
            message: A JSON-safe ``span_ended`` wire message.
        """
        try:
            line = _encode_line(message)
        except (TypeError, ValueError) as error:
            structlogger.warning(
                "tracing.genai.span_store.append_failed",
                error=str(error),
                error_type=type(error).__name__,
            )
            return
        with self._lock:
            lines = self._lines_by_conversation.pop(conversation_id, None)
            if lines is None:
                lines = deque()
            # Re-inserted at the end: the order is least recently appended first.
            self._lines_by_conversation[conversation_id] = lines
            lines.append(line)
            self._total_bytes += len(line)
            if len(lines) > MAX_REPLAY_SPANS:
                self._total_bytes -= len(lines.popleft())
            self._evict_over_budget(conversation_id)

    def read(
        self, conversation_id: str, limit: int = MAX_REPLAY_SPANS
    ) -> List[Dict[str, Any]]:
        """Return the conversation's newest kept span messages, oldest first.

        Args:
            conversation_id: The conversation to read.
            limit: Maximum number of messages to return.

        Returns:
            Fresh message dicts, at most *limit* of them; empty for a
            conversation with no history.
        """
        with self._lock:
            lines = list(self._lines_by_conversation.get(conversation_id, ()))
        messages = [_decode_line(line) for line in lines[-limit:]] if limit > 0 else []
        return [message for message in messages if message is not None]

    def prune_expired(self, now: Optional[float] = None) -> int:
        """Remove nothing: history ends with the process and is bounded in bytes.

        Args:
            now: Unused; accepted for the shared store interface.

        Returns:
            Always 0.
        """
        return 0

    def _evict_over_budget(self, appended_conversation_id: str) -> None:
        """Drop history until the budget holds; the caller holds the lock."""
        while self._total_bytes > self._max_total_bytes:
            oldest_conversation_id = next(iter(self._lines_by_conversation))
            if oldest_conversation_id != appended_conversation_id:
                dropped = self._lines_by_conversation.pop(oldest_conversation_id)
                self._total_bytes -= sum(len(line) for line in dropped)
                continue
            lines = self._lines_by_conversation[appended_conversation_id]
            self._total_bytes -= len(lines.popleft())
            if not lines:
                del self._lines_by_conversation[appended_conversation_id]


@functools.cache
def shared_in_memory_span_history_store() -> InMemorySpanHistoryStore:
    """Return the process-wide in-memory store, creating it on first use.

    Every Inspector channel of the process keeps its in-memory history in this
    one store, the way channels configured with the same directory share one
    set of files.
    """
    return InMemorySpanHistoryStore()


class SpanHistoryWriter:
    """Appends span messages to a store from one task on the server loop.

    Python has no non-blocking IO for regular files (``asyncio`` covers
    sockets and pipes only), so each append and the one prune on start run on
    the loop's default executor via ``loop.run_in_executor``; the task itself
    only awaits.

    ``submit`` never blocks and may be called from any thread (spans end on
    the event loop thread and on worker threads): it hands the message to the
    loop with ``call_soon_threadsafe``. Messages go onto an ``asyncio.Queue``
    and are dropped with a warning once ``max_pending`` are waiting, so a slow
    disk can only lose history, never stall a turn.

    :meth:`close` lets the task write what is already queued and then stop;
    the drain continues as long as the loop runs. :meth:`wait_closed` awaits
    it with a bound.
    """

    def __init__(
        self,
        store: SpanHistory,
        loop: asyncio.AbstractEventLoop,
        max_pending: int = DEFAULT_MAX_PENDING_WRITES,
    ) -> None:
        """Create the writer and start its task on ``loop``.

        Args:
            store: Destination of submitted messages.
            loop: The server event loop the writer task runs on.
            max_pending: Queue bound; messages beyond it are dropped.
        """
        self.store = store
        self._loop = loop
        self._max_pending = max_pending
        self._queue: Optional["asyncio.Queue[Optional[Tuple[str, Dict[str, Any]]]]"] = (
            None
        )
        self._task: Optional["asyncio.Task[None]"] = None
        self._closed = False
        self._dropped_warning_logged = False
        self._call_on_loop(self._start)

    def submit(self, conversation_id: str, message: Dict[str, Any]) -> None:
        """Queue one message for appending; drop it when the queue is full.

        Thread-safe. The message must not be mutated afterwards: it is
        serialized later, on the executor.
        """
        if self._closed:
            return
        self._call_on_loop(self._enqueue, (conversation_id, message))

    def close(self) -> None:
        """Stop accepting messages; the task stops after writing queued ones."""
        if self._closed:
            return
        self._closed = True
        self._call_on_loop(self._enqueue_stop)

    async def flush(self) -> None:
        """Wait until every message queued so far has been written.

        Must be awaited on the writer's loop.
        """
        await asyncio.sleep(0)
        if self._queue is not None:
            await self._queue.join()

    async def wait_closed(self, timeout: float = _WRITER_CLOSE_TIMEOUT_SECONDS) -> None:
        """Wait up to ``timeout`` seconds for the task to finish after close.

        Must be awaited on the writer's loop.
        """
        await asyncio.sleep(0)
        if self._task is None:
            return
        with contextlib.suppress(asyncio.TimeoutError, asyncio.CancelledError):
            await asyncio.wait_for(asyncio.shield(self._task), timeout)

    def _call_on_loop(self, callback: Callable[..., None], *args: Any) -> None:
        """Run ``callback`` on the writer's loop; drop it if the loop is closed."""
        try:
            self._loop.call_soon_threadsafe(callback, *args)
        except RuntimeError as error:
            structlogger.debug(
                "tracing.genai.span_store.loop_unavailable", error=str(error)
            )

    def _start(self) -> None:
        self._queue = asyncio.Queue()
        self._task = self._loop.create_task(self._run())

    def _enqueue(self, item: Tuple[str, Dict[str, Any]]) -> None:
        if self._queue is None:
            return
        # The bound is enforced here rather than by ``maxsize`` so the stop
        # sentinel can always be queued behind a full backlog.
        if self._queue.qsize() >= self._max_pending:
            if not self._dropped_warning_logged:
                self._dropped_warning_logged = True
                structlogger.warning(
                    "tracing.genai.span_store.write_queue_full",
                    max_pending=self._max_pending,
                )
            return
        self._queue.put_nowait(item)

    def _enqueue_stop(self) -> None:
        if self._queue is not None:
            self._queue.put_nowait(None)

    async def _run(self) -> None:
        """Prune once, then write queued messages until the stop sentinel."""
        queue = self._queue
        if queue is None:
            return
        await self._run_in_executor_guarded(self.store.prune_expired)
        while True:
            item = await queue.get()
            try:
                if item is None:
                    return
                await self._run_in_executor_guarded(self.store.append, *item)
            finally:
                queue.task_done()

    async def _run_in_executor_guarded(
        self, function: Callable[..., Any], *args: Any
    ) -> None:
        """Run *function* on the executor; a failure is logged, never raised.

        The store contains its own IO errors, so anything reaching here is
        unexpected. It is logged so the task keeps writing later messages:
        history is a convenience and must not stop on one bad write.
        """
        try:
            await self._loop.run_in_executor(None, function, *args)
        except Exception as error:
            structlogger.warning(
                "tracing.genai.span_store.write_task_error",
                error=str(error),
                error_type=type(error).__name__,
            )


def history_file_name(conversation_id: str) -> str:
    """Return the history file name for a conversation id.

    A truncated SHA-256 hex digest: fixed length, hex only, so no id can
    produce a path separator, ``..`` or a reserved name.
    """
    digest = hashlib.sha256(conversation_id.encode("utf-8", "surrogatepass"))
    return digest.hexdigest()[:_HASH_LENGTH] + _HISTORY_FILE_SUFFIX


def _encode_line(message: Dict[str, Any]) -> bytes:
    """Serialize one message as a newline-terminated compact JSON line."""
    serialized = json.dumps(message, ensure_ascii=False, separators=(",", ":"))
    return (serialized + "\n").encode("utf-8")


def _write_all(file_descriptor: int, data: bytes) -> None:
    """Write every byte of ``data``; ``os.write`` may write partially."""
    view = memoryview(data)
    while view:
        written = os.write(file_descriptor, view)
        view = view[written:]


def _read_file(path: Path) -> bytes:
    """Read a history file without following a symlink at its path."""
    file_descriptor = os.open(path, os.O_RDONLY | _OPEN_FLAGS_EXTRA)
    with os.fdopen(file_descriptor, "rb") as history_file:
        return history_file.read()


def _parse_last_lines(
    content: bytes, conversation_id: str, limit: int
) -> List[Dict[str, Any]]:
    """Decode the last *limit* complete JSONL lines of ``conversation_id``."""
    lines = content.split(b"\n")
    # The segment after the last newline is empty or an unfinished write.
    complete_lines = lines[:-1]
    newest_first: List[Dict[str, Any]] = []
    for raw_line in reversed(complete_lines):
        if len(newest_first) >= limit:
            break
        message = _decode_line(raw_line)
        if message is not None and _belongs_to(message, conversation_id):
            newest_first.append(message)
    newest_first.reverse()
    return newest_first


def _decode_line(raw_line: bytes) -> Optional[Dict[str, Any]]:
    """Parse one line into a message dict, or ``None`` when malformed."""
    if not raw_line.strip():
        return None
    try:
        message = json.loads(raw_line)
    except ValueError:
        return None
    return message if isinstance(message, dict) else None


def _belongs_to(message: Dict[str, Any], conversation_id: str) -> bool:
    """Whether the message's span is stamped with ``conversation_id``.

    Guards against a (vanishingly unlikely) hash-prefix collision mixing two
    conversations' spans.
    """
    attributes = message.get("attributes")
    return (
        isinstance(attributes, dict)
        and attributes.get(semconv.RASA_CONVERSATION_ID) == conversation_id
    )


@contextlib.contextmanager
def _exclusive_lock(file_descriptor: int) -> Iterator[None]:
    """Hold an exclusive advisory lock on the file; no-op without ``fcntl``."""
    if fcntl is None:  # pragma: no cover - Windows
        yield
        return
    fcntl.flock(file_descriptor, fcntl.LOCK_EX)
    try:
        yield
    finally:
        fcntl.flock(file_descriptor, fcntl.LOCK_UN)
