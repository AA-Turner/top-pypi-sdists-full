from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from bitfab.constants import _replay_context
from bitfab.stream_finalization import StreamFinalizationError

KEPT_FAILURE_KEY = "kept_replay_failure"


class MissingRecordingError(RuntimeError):
    pass


def keep_replay_failure(error: BaseException) -> None:
    replay_context = _replay_context.get()
    if replay_context is not None:
        replay_context.setdefault(KEPT_FAILURE_KEY, error)


def kept_replay_failure() -> BaseException | None:
    return (_replay_context.get() or {}).get(KEPT_FAILURE_KEY)


def raise_kept_replay_failure() -> None:
    failure = kept_replay_failure()
    if failure is not None:
        raise failure


def failing_output_when_kept(output: Any) -> Any:
    failure = kept_replay_failure()
    if failure is not None:
        raise StreamFinalizationError(str(failure), output)
    return output


@contextmanager
def keeping_replay_failures(
    kinds: type[BaseException] | tuple[type[BaseException], ...],
) -> Iterator[None]:
    try:
        yield
    except kinds as error:
        keep_replay_failure(error)
        raise
