"""How a row ingestion's call asks for another: ``context.continuation`` and ``continue_with``.

An ingestion whose extract outlasts one function invocation returns one page per call and
names where the next call goes on (see ``docs/pipeline-engine-continuation-spec.md``). The
value is the workspace's; the platform carries it and never reads it. It is any JSON value
except ``None``, at most :data:`MAX_CONTINUATION_BYTES` encoded, and it is checked when it is
given, in the call that gave it. A call may also ask that the next call start no sooner than a
number of seconds after its own leg ends (``after_seconds``), for a provider that demands a gap
between requests longer than a call could wait: a finite number over 0 and at most
:data:`MAX_CONTINUE_AFTER_SECONDS`, checked when it is given as the value is.

Only the SegmentStream engine calls a function more than once in an attempt. ``s.Context`` is
Dagster's asset context, the one annotation Dagster accepts; the authoring adapter extends the
context of every asset call with the two members (:func:`with_continuation`), and type checkers
see them through :class:`Context`. On Dagster ``continuation`` is always ``None`` and
``continue_with`` refuses. The engine's own context mixes in :class:`Continuable` and hands
each call a :class:`CallContinuation`.
"""

from __future__ import annotations

import json
import math
from typing import Any

import dagster as dg

from segmentstream._ingestion._errors import IngestionError

#: The largest continuation, in bytes of its JSON encoding.
MAX_CONTINUATION_BYTES = 256 * 1024
#: The longest delay a call may ask for before the next call of its attempt, in seconds. Its
#: reason is the engine's, where it is named among the engine's bounds
#: (``segmentstream.engine.limits``); it is defined here, beside the API that refuses a longer
#: one in the call that asks, as the continuation's own bound is.
MAX_CONTINUE_AFTER_SECONDS = 3600.0

type JsonValue = None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]


class ContinuationRefused(IngestionError):
    """A continuation that cannot be carried, or a call that cannot continue.

    It fails the attempt and is never retried: the same code would ask for the same again.
    """


def encode_continuation(state: object) -> bytes:
    """The continuation's JSON encoding; refuses one that cannot be carried unchanged.

    Refused: ``None`` (which would mean no continuation), a value JSON cannot encode, one that
    decodes to something else (a tuple, a non-string key, a subclass of a JSON type) and one
    over :data:`MAX_CONTINUATION_BYTES`, with its measured size.
    """
    if state is None:
        raise ContinuationRefused(
            "continue_with needs a value to continue from; None would mean the call is the last."
        )
    try:
        encoded = json.dumps(
            state, allow_nan=False, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError) as error:
        raise ContinuationRefused(
            f"A continuation must be a JSON value; {type(state).__name__} cannot be encoded: "
            f"{error}"
        ) from error
    if len(encoded) > MAX_CONTINUATION_BYTES:
        raise ContinuationRefused(
            f"A continuation is at most {MAX_CONTINUATION_BYTES:,} bytes encoded as JSON; this "
            f"one is {len(encoded):,}. Carry a cursor or an offset, never data."
        )
    try:
        unchanged = _same(state, json.loads(encoded))
    except RecursionError:
        unchanged = False
    if not unchanged:
        raise ContinuationRefused(
            "A continuation must survive a JSON round trip unchanged: use dicts with string "
            "keys, lists, strings, numbers, booleans and None, not tuples, dates or subclasses."
        )
    return encoded


def check_after_seconds(after_seconds: object) -> float:
    """The delay a call asked for before the next call, in seconds; refuses any other value.

    Refused: anything but an ``int`` or a ``float`` (a ``bool``, a string, ``None``), a number
    that is not finite, one not greater than 0, and one over :data:`MAX_CONTINUE_AFTER_SECONDS`.
    """
    if isinstance(after_seconds, bool) or not isinstance(after_seconds, int | float):
        raise ContinuationRefused(
            "after_seconds must be a number of seconds, not "
            f"{type(after_seconds).__name__}: {after_seconds!r}."
        )
    try:
        seconds = float(after_seconds)
    except OverflowError:
        seconds = math.inf
    if not math.isfinite(seconds) or seconds <= 0:
        raise ContinuationRefused(
            f"after_seconds must be a finite number of seconds greater than 0; it is "
            f"{after_seconds!r}."
        )
    if seconds > MAX_CONTINUE_AFTER_SECONDS:
        raise ContinuationRefused(
            f"after_seconds is at most {MAX_CONTINUE_AFTER_SECONDS:,g}; it is {seconds:,g}. A "
            "longer wait is asked for again by a call that returns no rows and continues."
        )
    return seconds


def _same(given: object, decoded: object) -> bool:
    if type(given) is not type(decoded):
        return False
    if isinstance(given, dict):
        assert isinstance(decoded, dict)
        return given.keys() == decoded.keys() and all(_same(given[k], decoded[k]) for k in given)
    if isinstance(given, list):
        assert isinstance(decoded, list)
        return len(given) == len(decoded) and all(map(_same, given, decoded))
    return given == decoded


class CallContinuation:
    """One call's continuation: the value it was handed and the one it asks its next call for.

    The engine makes one for each call of a step's function, with the value the previous call
    of the attempt asked for (``None`` on the attempt's first call), and reads
    :meth:`requested` once the call has returned, and :attr:`after_seconds` beside it. A value
    and a delay are checked when they are given, so the call that gives a bad one fails there;
    and the refusal is kept, so a call whose code caught it still fails when it returns rather
    than end as the attempt's last call.
    """

    def __init__(self, carried: JsonValue = None, *, refusal: str | None = None) -> None:
        self._carried = carried
        self._refusal = refusal
        self._asked = False
        self._encoded: bytes | None = None
        self._state: JsonValue = None
        self._after_seconds: float | None = None
        self._refused: ContinuationRefused | None = None

    @classmethod
    def for_call(cls, concept: str, carried: JsonValue = None) -> CallContinuation:
        """The continuation of a call of a step of ``concept``: only an ingestion may continue."""
        if concept == "ingestion":
            return cls(carried)
        if carried is not None:
            raise ValueError("Only an ingestion's call is handed a continuation.")
        return cls(
            refusal=f"continue_with is for ingestions that return rows; a {concept} cannot "
            "continue."
        )

    @property
    def carried(self) -> JsonValue:
        """What ``context.continuation`` returns: ``None`` on an attempt's first call."""
        return self._carried

    def ask(self, state: object, after_seconds: object = None) -> None:
        """``context.continue_with``: checks and keeps the value and the delay together; the last
        call stands, a delay it did not give included."""
        self._asked = True
        try:
            if self._refusal is not None:
                raise ContinuationRefused(self._refusal)
            encoded = encode_continuation(state)
            after = None if after_seconds is None else check_after_seconds(after_seconds)
        except ContinuationRefused as refused:
            if self._refused is None:
                self._refused = refused
            raise
        self._encoded = encoded
        # Kept as decoded, so changing the given object afterwards changes nothing carried.
        self._state = json.loads(encoded)
        self._after_seconds = after

    @property
    def asked(self) -> bool:
        """Whether the call called ``continue_with``, accepted or not."""
        return self._asked

    @property
    def after_seconds(self) -> float | None:
        """The delay the kept value was given with, in seconds; ``None`` for none."""
        return self._after_seconds

    @property
    def encoded_size(self) -> int | None:
        """The size of the kept value's encoding; ``None`` while none is kept."""
        return None if self._encoded is None else len(self._encoded)

    def requested(self, *, returned_rows: bool = True) -> JsonValue:
        """After the call: the value its next call starts from, ``None`` when it was the last.

        Raises the first refusal the call met, even one its code caught, and refuses a call
        that asked to continue but returned no rows (an ingestion that returned a table).
        """
        if self._refused is not None:
            raise self._refused
        if self._asked and not returned_rows:
            raise ContinuationRefused(
                "continue_with is for ingestions that return rows; an ingestion that returns a "
                "table cannot continue."
            )
        return self._state


class Continuable:
    """The members of ``s.Context`` a row ingestion continues by.

    A context makes them work by returning the call's :class:`CallContinuation` from
    :meth:`_call_continuation`; one that returns ``None`` has no continuation, and its
    ``continue_with`` refuses with :meth:`_continuation_unavailable`.
    """

    @property
    def continuation(self) -> Any:
        """``None`` on an attempt's first call, else the value the previous call continued with."""
        call = self._call_continuation()
        return None if call is None else call.carried

    def continue_with(self, state: object, *, after_seconds: float | None = None) -> None:
        """Asks for another call, which starts from ``state``; the last call's value stands.

        ``state`` is any JSON value except ``None``, at most 256 KB encoded. A value that would
        not survive a JSON round trip unchanged is refused here, and the attempt fails.

        ``after_seconds`` asks that the next call start no sooner than that many seconds after
        this call's leg ends: never exactly then, and later when the engine is busy. It is a
        finite number over 0 and at most an hour, for a provider that demands a gap between
        requests no call could wait through; the engine ends the leg after this call and
        waits without running a function. A wait of a few seconds belongs in the call itself
        (``time.sleep``). A longer wait is asked for again by a call that returns no rows and
        continues. Anything else is refused here, and the attempt fails. Calling this twice
        keeps the last call's value and delay together, so a last call without a delay asks
        for none.
        """
        call = self._call_continuation()
        if call is None:
            raise ContinuationRefused(self._continuation_unavailable())
        call.ask(state, after_seconds)

    def _call_continuation(self) -> CallContinuation | None:
        return None

    def _continuation_unavailable(self) -> str:
        return (
            "continue_with needs the SegmentStream engine; on Dagster an ingestion returns all "
            "of its rows from one call."
        )


class Context(Continuable, dg.AssetExecutionContext):
    """Dagster's asset context as an asset's call sees it, and what type checkers see as
    ``s.Context``: ``continuation`` is ``None`` and ``continue_with`` refuses, since
    continuation needs the SegmentStream engine."""


def with_continuation(context: object) -> object:
    """Dagster's context for an asset's call as an ``s.Context``: the same object, its class
    extended with :class:`Continuable` so nothing else about it changes."""
    if isinstance(context, Continuable) or not isinstance(context, dg.AssetExecutionContext):
        return context
    context.__class__ = _continuable(type(context))
    return context


#: Dagster's context classes, each extended with the continuation members once.
_CONTINUABLE: dict[type, type[Context]] = {dg.AssetExecutionContext: Context}


def _continuable(base: type[dg.AssetExecutionContext]) -> type[Context]:
    extended = _CONTINUABLE.get(base)
    if extended is None:
        # A context of Dagster's own direct invocation, say: its overrides stay ahead of ours.
        extended = type(base.__name__, (Context, base), {"__module__": base.__module__})
        _CONTINUABLE[base] = extended
    return extended


__all__ = [
    "MAX_CONTINUATION_BYTES",
    "MAX_CONTINUE_AFTER_SECONDS",
    "CallContinuation",
    "Context",
    "Continuable",
    "ContinuationRefused",
    "JsonValue",
    "check_after_seconds",
    "encode_continuation",
    "with_continuation",
]
