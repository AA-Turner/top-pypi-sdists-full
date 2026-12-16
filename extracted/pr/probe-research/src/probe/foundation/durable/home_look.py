"""A job's touch of Probe's folders in the home, kept off its thread and bounded once an SDK client set the runner
(`sdk.delivery.sink.run_on_home`): a home that stopped answering never holds a job (cluster smoke S6). Stdlib only."""

from __future__ import annotations

import contextlib
import contextvars
import copy
import errno
import threading
import time
from pathlib import Path
from typing import Any, Callable, Iterator

#: How old an answer may serve while the home does not answer: what its file said that long ago at most (the
#: relay's `BackgroundRead.STALE_S` too). Past it, a read that cannot answer raises `HomeNotAnswering`.
LAST_ANSWER_SECONDS = 300.0

#: `sdk.delivery.sink.run_on_home`, set when the SDK's delivery loads; none in a process without it (the CLI, a
#: service), where a look runs on its caller's thread as it always did.
_runner: list[Callable[..., Any]] = []


def set_home_look_runner(runner: Callable[..., Any]) -> None:
    """Every later `run_home_look` goes through ``runner`` (``runner(look, default, folder, bound=...)``)."""
    _runner[:] = [runner]


def run_home_look(look: Callable[[], Any], default: Any, folder: object, *, bound: float = 0.0) -> Any:
    """``look()`` through the runner (its answer, or ``default`` when the home did not answer), else on this thread."""
    if not _runner:
        return look()
    return _runner[0](look, default, folder, bound=bound)


class HomeNotAnswering(Exception):
    """A home file inside `use_bounded_home_reads` did not answer and no answer of it is `LAST_ANSWER_SECONDS` old: the
    caller must not go on as if the file were empty (a config read as empty loses its workspace limit). Never an
    `OSError`, which readers take for "no file"."""


#: How long an object set up from home files (a client: its device id, outbox note, CA bundle) may take.
SETUP_SECONDS = 5.0

#: Errors a sick network mount gives: no answer, never an empty file. Any other `OSError` reads as ``unread``.
NO_ANSWER_ERRNOS = frozenset({errno.EIO, errno.ESTALE, errno.ETIMEDOUT, errno.EAGAIN, errno.EINTR})

#: path -> (when the read that answered began, its answer).
_last_answers: dict[str, tuple[float, Any]] = {}
_last_answers_lock = threading.Lock()
_is_bounded: contextvars.ContextVar[bool] = contextvars.ContextVar("probe_bounded_home_reads", default=False)


@contextlib.contextmanager
def use_bounded_home_reads() -> Iterator[None]:
    """`load_home_file` on this thread takes the runner's bound until the block ends (a drain's credential lookups:
    a frozen home held a job's delivery for the whole freeze, cluster smoke S6)."""
    token = _is_bounded.set(True)
    try:
        yield
    finally:
        _is_bounded.reset(token)


def load_home_file(path: Path, load: Callable[[], Any], *, unread: Any) -> Any:
    """``load()``, a read of ``path`` in the home that raises `OSError` when it fails (a missing file is an answer).
    Outside `use_bounded_home_reads`: on this thread, ``unread`` for an `OSError`, as always. Inside: through the runner; a
    home that does not answer, or answers with a sick mount's error (`NO_ANSWER_ERRNOS`), serves the last answer up
    to `LAST_ANSWER_SECONDS` old, else raises `HomeNotAnswering`. A read that answers after its hand-back is kept."""
    if not _is_bounded.get() or not _runner:
        try:
            return load()
        except OSError:
            return unread
    key = str(path)

    def load_and_keep() -> tuple[float, Any]:
        began = time.monotonic()
        try:
            answer = load()
        except OSError as exc:
            if exc.errno in NO_ANSWER_ERRNOS:
                raise
            answer = unread  # EACCES, ENOTDIR, ELOOP: an answer that will not change, read as before
        with _last_answers_lock:
            if began >= _last_answers.get(key, (float("-inf"), None))[0]:
                _last_answers[key] = (began, copy.deepcopy(answer))  # a caller may change its own copy
        return began, answer

    try:
        fresh = _runner[0](load_and_keep, None, Path(path).parent, bound=0.0)
    except OSError:  # a sick mount's error is no answer: never kept, never read as an empty file
        fresh = None
    if fresh is not None:
        return fresh[1]
    with _last_answers_lock:
        last = _last_answers.get(key)
    if last is None or time.monotonic() - last[0] > LAST_ANSWER_SECONDS:
        raise HomeNotAnswering(f"{path} did not answer (the home is not answering)")
    return copy.deepcopy(last[1])


def build_off_home(build: Callable[[], Any], folder: Path) -> Any:
    """``build()``, an object set up from files in the home: on this thread as always, or inside
    `use_bounded_home_reads` on the runner within `SETUP_SECONDS`, raising `HomeNotAnswering` when it does not finish."""
    if not _is_bounded.get() or not _runner:
        return build()
    not_built = object()
    built = _runner[0](build, not_built, Path(folder), bound=SETUP_SECONDS)
    if built is not_built:
        raise HomeNotAnswering(f"set-up from {folder} did not finish (the home is not answering)")
    return built
