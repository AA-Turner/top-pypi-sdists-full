"""The completion history of each Workflow model call: its mode and its store.

The completion activity asks the installed mode source for its mode on each call and records
the answer in its result. Workflow code reads only the recorded answer, so a replay schedules the
same commands whatever the source answers later. Without a store, a call is `off` and no source is
asked; with one, a call is `on` when no source is installed.

The mode source exists for the rollout only: a worker that installs none takes the store as its
only switch. Once no worker installs one, the mode and `shadow` are removed.

The store keeps the model messages of a Session outside Temporal. The Harness defines only its
port: the worker installs an adapter, so the Harness never imports the storage it uses.
"""

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

import temporalio.exceptions

from ...completion.state import CompletionHistoryMode, CompletionHistoryRef
from ...logging import get_logger

type CompletionHistoryModeSource = Callable[[str | None], Awaitable[CompletionHistoryMode]]
"""Answers the mode of one model call from its Session id, which is None when the call has none."""

# A source that cannot answer quickly must not hold the model call.
_MODE_TIMEOUT_SECONDS = 1.0
logger = get_logger(__name__)
_mode_source: CompletionHistoryModeSource | None = None


def set_completion_history_mode_source(source: CompletionHistoryModeSource) -> Callable[[], None]:
    """Install the process-wide source of the completion history mode.

    Install it once during worker startup. The source is called in the completion activity, once
    per attempt, so it can answer from a live flag. A source that raises or takes longer than one
    second gives `off` for that call.

    Returns a function that removes the source. It does nothing when another source replaced it.
    """

    global _mode_source
    _mode_source = source

    def remove() -> None:
        global _mode_source
        if _mode_source is source:
            _mode_source = None

    return remove


async def completion_history_mode(session_id: str | None) -> CompletionHistoryMode:
    """The mode of one model call.

    `off` without a store, whatever the source would answer: the call has nowhere to keep its
    history. With a store, the source's answer, `on` with no source, and `off` when the source
    fails or is slow.
    """

    if _store is None:
        return CompletionHistoryMode.OFF
    source = _mode_source
    if source is None:
        return CompletionHistoryMode.ON
    try:
        async with asyncio.timeout(_MODE_TIMEOUT_SECONDS):
            return await source(session_id)
    except Exception as error:
        if temporalio.exceptions.is_cancelled_exception(error):
            raise
        logger.warning(
            "Completion history mode unknown, the call runs with it off",
            error_type=type(error).__name__,
            exc_info=error,
        )
        return CompletionHistoryMode.OFF


class CompletionHistoryUnavailableError(Exception):
    """A stored completion history reference cannot be read or extended permanently.

    Raised when a reference belongs to another backend, is malformed, or names a head the store
    no longer holds. Signals the caller to fall back once to sending the full message list.
    """


class CompletionHistoryPayloadTooLargeError(CompletionHistoryUnavailableError):
    """A completion history append exceeds the store's payload size limit."""


@dataclass(frozen=True, slots=True)
class CompletionHistoryReadResult:
    """The records of one stored history, from its first append to the head that was read."""

    # Wrapped in a dataclass so read metadata can be added without breaking the port signature.
    records: list[str]
    cache_outcome: Literal["hit", "partial", "miss"] | None = None
    download_bytes: int | None = None
    download_payloads: int | None = None


class CompletionHistoryStore(Protocol):
    """The port to the storage of completion histories.

    A history is a chain of immutable appends. Each append gives a new head, and the heads before
    it stay readable, so two appends on the same base make two branches.

    Error contract: raise `CompletionHistoryUnavailableError` (or
    `CompletionHistoryPayloadTooLargeError` when an append exceeds the store's payload limit) for
    permanent or unreadable references. Any other exception is treated the same way: the Harness
    never retries a failed store call. An adapter that should survive transient failures retries
    them itself within the activity's read timeout and append wait.
    """

    async def read(
        self, ref: CompletionHistoryRef, *, session_id: str | None = None
    ) -> CompletionHistoryReadResult:
        """The records of every append from the first one to `ref`, in append order.

        Raises `CompletionHistoryUnavailableError` when the reference is permanently unreadable
        (unknown head, wrong backend, or corrupt payload). Any other exception also triggers one
        full-list fallback; an adapter that should survive transient failures retries them itself.
        """
        ...

    async def append(
        self,
        *,
        base: CompletionHistoryRef | None,
        records: Sequence[str],
        sequence_key: str,
        session_id: str | None = None,
    ) -> CompletionHistoryRef:
        """Append `records`, which must not be empty, after `base` and return the new head.

        With no `base`, the append starts a new history, which `sequence_key` names within the
        Workflow run: a retried first append gets the same history. The same records appended
        again after the same base give the same head. Raises `CompletionHistoryUnavailableError`
        when `base` is permanently unreadable (or `CompletionHistoryPayloadTooLargeError` when the
        payload exceeds the store limit). Any failure keeps the previous head without failing the
        model call; an adapter that should survive transient failures retries them itself.
        """
        ...


_store: CompletionHistoryStore | None = None


def set_completion_history_store(store: CompletionHistoryStore) -> Callable[[], None]:
    """Install the process-wide completion history store.

    Install it once during worker startup. `harness_model_completion` reads it via
    `completion_history_store()`.

    Returns a function that removes the store. Calling it again does nothing, even after the store
    is installed again, or when another store replaced it.
    """

    global _store
    _store = store
    removed = False

    def remove() -> None:
        # Once called, this function never removes a later installation of the store.
        nonlocal removed
        global _store
        if removed:
            return
        removed = True
        if _store is store:
            _store = None

    return remove


def completion_history_store() -> CompletionHistoryStore | None:
    """The installed completion history store, or None when the worker has none."""

    return _store


__all__ = [
    "CompletionHistoryMode",
    "CompletionHistoryModeSource",
    "CompletionHistoryPayloadTooLargeError",
    "CompletionHistoryReadResult",
    "CompletionHistoryStore",
    "CompletionHistoryUnavailableError",
    "completion_history_mode",
    "completion_history_store",
    "set_completion_history_mode_source",
    "set_completion_history_store",
]
