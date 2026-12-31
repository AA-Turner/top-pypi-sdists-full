"""Ambient below-run coordinate context: the ``run.unit(...)`` surface (server PR prbe-ai/research-os#177 split sub-run identity into flat ``coords`` and ids maps). Details: DESIGN.md."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Any, Mapping

from ....foundation.coordinates import MAX_COORDS, MAX_LABELS, PREFIX_CHARS, CoordinateChange, FitReason, fit_coordinate
from ....foundation.safe_warn import safe_warn as _diagnostics
from ...guard import guard_methods
from .failure import identifiers, remember

#: (coords, labels) of the innermost active unit. The default is a shared
#: empty pair; every mutation path builds fresh dicts, so it is never written.
_STATE: ContextVar[tuple[dict[str, Any], dict[str, Any]]] = ContextVar(
    "probe_unit_context", default=({}, {})
)


# Diagnostic context has explicit ownership. The legacy coordinate API is
# ambient; its maps cannot establish which run owns an inherited sample.
_FAILURE_STATE: ContextVar[tuple[str | None, dict[str, Any]]] = ContextVar(
    "probe_failure_unit", default=(None, {})
)


def failure_values(run_id: str | None, explicit: dict[str, Any] | None = None) -> dict[str, Any]:
    owner, values = _FAILURE_STATE.get()
    return {**(values if run_id and owner == run_id else {}), **identifiers(explicit or {})}


#: (map, key's start, reason) already warned about: once per process. Bounded: past _MAX_WARNED entries, one more
#: warning per (map, reason) and then none, however many distinct keys a run sends.
_WARNED: set[tuple[str, str, FitReason]] = set()
_MAX_WARNED = 256
_WARNED_KEY_CHARS = 64


def _flat(mapping: Mapping[str, Any] | None, what: str) -> dict[str, Any]:
    """A copy of ``mapping``. Its keys and values are fitted at send (`fit_coordinate`); only a map that is not a
    mapping at all raises, a typo the caller sees on the first run."""
    if mapping is None:
        return {}
    if not isinstance(mapping, Mapping):
        raise TypeError(f"{what} must be a flat mapping, got {type(mapping).__name__}")
    return dict(mapping)


def _get_warned_key(change: CoordinateChange) -> tuple[str, str, FitReason]:
    if len(_WARNED) >= _MAX_WARNED:
        return change.map_name, "", change.reason
    return change.map_name, change.key[:_WARNED_KEY_CHARS], change.reason


def _warn_changes(changes: tuple[CoordinateChange, ...]) -> None:
    """Say once per process what the fit stored other than as sent, at the caller's line that sent it."""
    fresh = []
    for change in changes:
        warned_key = _get_warned_key(change)
        if warned_key not in _WARNED:
            _WARNED.add(warned_key)
            fresh.append(change)
    if not fresh:
        return
    stacklevel = _diagnostics.get_user_stacklevel()
    folded: dict[tuple[str, str], list[str]] = {}
    for change in fresh:
        if change.reason is FitReason.FOLDED:
            folded.setdefault((change.map_name, change.stored_key), []).append(change.key)
        else:
            _diagnostics.warn(_describe(change), stacklevel=stacklevel)
    for (map_name, stored_key), keys in folded.items():
        limit = MAX_COORDS if map_name == "coords" else MAX_LABELS
        _diagnostics.warn(
            f"probe: {map_name} holds more keys than the {limit} Probe stores one by one, so "
            f"{', '.join(_show(key) for key in keys[:5])}{' and more' if len(keys) > 5 else ''} went into "
            f"{map_name}[{stored_key!r}]; keys folded there cannot be filtered by their own name.",
            stacklevel=stacklevel,
        )


def _describe(change: CoordinateChange) -> str:
    where = f"{change.map_name}[{_show(change.key)}]"
    if change.reason is FitReason.MOVED:
        return (f"probe: {_show(change.key)} is both a coord and a label, with different values; the coord keeps the "
                f"key and the label is stored as labels[{change.stored_key!r}].")
    if change.reason is FitReason.MOVED_FOLDED:
        return (f"probe: {_show(change.key)} is both a coord and a label, with different values; the coord keeps the "
                f"key and the label went into labels[{change.stored_key!r}] with other keys, where a filter cannot "
                "name it by its own key.")
    if change.reason is FitReason.NOT_TEXT_KEY:
        return f"probe: the {change.map_name} key {_show(change.key)} is not text; Probe stores it as text plus a fingerprint."
    if change.reason is FitReason.LONG_TEXT:
        return (f"probe: {where} is {change.size:,} chars; Probe stores the first {PREFIX_CHARS} plus a fingerprint. "
                "Put long text in a sample or a file.")
    said = {
        FitReason.UNSTORABLE_TEXT: "holds a NUL or an invalid character; Probe stores it escaped",
        FitReason.NESTED: "is not a flat value; Probe stores its JSON text",
        FitReason.NOT_FINITE: "is NaN or infinite; Probe stores it as text",
        FitReason.BIG_INT: "is past the 64-bit integer range; Probe stores its digits",
    }[change.reason]
    return f"probe: {where} {said} plus a fingerprint; a filter with the value as sent still finds it."


def _show(key: str) -> str:
    return repr(key if len(key) <= 60 else key[:57] + "...")


def _fit(coords: dict[str, Any], labels: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any]]:
    """The maps as the server stores them (closing leftovers item 1): fitted once, here, at the last merge before a
    send, so how units nest never changes what is stored (O3). Warns once per change."""
    fitted = fit_coordinate(coords, labels)
    if fitted.changes:
        _warn_changes(fitted.changes)
    return fitted.coords, fitted.labels


def current() -> tuple[dict[str, Any], dict[str, Any]]:
    """The ambient ``(coords, labels)`` pair — copies, safe for the caller to own."""
    coords, labels = _STATE.get()
    return dict(coords), dict(labels)


def merged(
    coords: Mapping[str, Any] | None = None,
    labels: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Ambient maps with explicit call-site maps merged over them, as a write sends them.

    The call site wins per key. The result is fitted (`_fit`): a key in both maps
    stays a coord and a different label value moves to ``<key>.label``.
    """
    return _fit(*merge_maps(coords, labels))


def merge_maps(
    coords: Mapping[str, Any] | None = None,
    labels: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """`merged` without the fit: for a caller that hands the maps on to the producers, which fit them at send. Merging
    the result over the same ambient unit again gives it back unchanged (O3)."""
    ambient_coords, ambient_labels = _STATE.get()
    return {**ambient_coords, **_flat(coords, "coords")}, {**ambient_labels, **_flat(labels, "labels")}


@contextmanager
def detached():
    """No ambient unit inside the block: for a write that belongs to the RUN,
    not to whichever unit happened to be open when it fired (the resume guard's
    counter event -- the server sets an event's coordinate once, so inheriting one
    unit's would refuse every later write from another)."""
    token = _STATE.set(({}, {}))
    try:
        yield
    finally:
        _STATE.reset(token)


def merged_coords(coords: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Ambient coords with explicit coords merged over them (call site wins).

    For producers that carry only a coordinate (timeline_events): ambient *labels* are
    deliberately not consulted, so an event write can never trip the
    coords/labels overlap check on a map it does not send.
    """
    ambient_coords, _ = _STATE.get()
    return _fit({**ambient_coords, **_flat(coords, "coords")}, None)[0]


class UnitContext:
    """``with run.unit(coords=..., labels=...):`` — see :meth:`Run.unit`.

    Re-entrant per instance is NOT supported (one token per instance); create a
    fresh unit per ``with`` block, which is what the surface reads as anyway.
    """

    def __init__(
        self,
        *,
        coords: Mapping[str, Any] | None = None,
        labels: Mapping[str, Any] | None = None,
        run_id: str | None = None,
    ) -> None:
        # A non-mapping raises here, at the declaration site; everything else is fitted at send.
        self._coords = _flat(coords, "coords")
        self._labels = _flat(labels, "labels")
        self._token: Token | None = None
        self._run_id = run_id
        self._failure_token: Token | None = None

    def __enter__(self) -> "UnitContext":
        parent_coords, parent_labels = _STATE.get()
        coords = {**parent_coords, **self._coords}
        labels = {**parent_labels, **self._labels}
        self._token = _STATE.set((coords, labels))
        self._failure_token = _FAILURE_STATE.set((self._run_id, {
            **failure_values(self._run_id), **identifiers({**self._coords, **self._labels}),
        }))
        return self

    def __exit__(self, *exc: object) -> None:
        try:
            if len(exc) > 1 and isinstance(exc[1], BaseException):
                from .failure import remember

                remember(exc[1], self._run_id, failure_values(self._run_id))
        except BaseException:  # noqa: BLE001 -- keep the original failure
            pass
        finally:
            if self._failure_token is not None:
                _FAILURE_STATE.reset(self._failure_token)
                self._failure_token = None
        if self._token is not None:
            _STATE.reset(self._token)
            self._token = None


class FailureContext:
    """``with probe.context(batch_id=..., epoch=...):`` — see :meth:`Run.context`.

    The failure-only half of :class:`UnitContext`: it sets the diagnostic state
    a crash report reads (``_FAILURE_STATE``) and NEVER the coords/labels
    ``_STATE`` that producers fold into payloads, so everything logged inside
    the block is sent exactly as it would be outside it. That is the whole
    reason it exists: a per-batch unit label stops a curve plotting and a
    per-batch coord shreds it into one-point series.

    Entered once per batch, so it does no I/O and never raises into the caller:
    values :func:`~probe.sdk.run.context.failure.identifiers` cannot use are
    dropped, and with no owning run it is a no-op. One token per instance, like
    :class:`UnitContext`: create a fresh one per ``with`` block.
    """

    __slots__ = ("_run_id", "_values", "_token")

    def __init__(self, run_id: str | None, ids: dict[str, Any] | None = None) -> None:
        self._run_id = run_id if isinstance(run_id, str) and run_id else None
        # identifiers() swallows everything, so a hostile value costs the
        # context, never the caller.
        self._values = identifiers(ids) if isinstance(ids, dict) else {}
        self._token: Token | None = None

    def __enter__(self) -> "FailureContext":
        if self._run_id is not None:
            try:
                self._token = _FAILURE_STATE.set(
                    (self._run_id, {**failure_values(self._run_id), **self._values})
                )
            except Exception:  # noqa: BLE001 -- optional context cannot break the loop
                self._token = None
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        try:
            if isinstance(exc, BaseException) and self._run_id is not None:
                remember(exc, self._run_id, failure_values(self._run_id))
        except BaseException:  # noqa: BLE001 -- keep the original failure
            pass
        finally:
            token, self._token = self._token, None
            if token is not None:
                try:
                    _FAILURE_STATE.reset(token)
                except (ValueError, RuntimeError):
                    # Exited in another Context -- a generator that yielded
                    # inside the block and was resumed or closed elsewhere. The
                    # reset cannot happen here, so the value can outlive the
                    # block in the context that entered it: never `yield` inside
                    # `probe.context` (the skill says so).
                    pass


def _return_context(context: Any, *_args: Any) -> Any:
    return context


# Enter and exit never stop the block for a Probe reason (a map that is not a mapping warns); the block's own error passes.
guard_methods(UnitContext, prefix="run.unit", fallbacks={"__enter__": _return_context})
guard_methods(FailureContext, prefix="probe.context", fallbacks={"__enter__": _return_context})
