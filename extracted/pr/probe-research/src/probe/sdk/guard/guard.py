"""The SDK's one guard (D30): a Probe failure below the bar warns once, is counted on `run.losses` and never stops
training; one on `CRITICAL` stops it. The bar and each entry: DESIGN.md."""

from __future__ import annotations

import contextlib
import contextvars
import functools
import inspect
import os
import threading
from collections.abc import Callable, Collection, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from .. import errors
from ...foundation.safe_warn import safe_warn as _diagnostics
from ..run.losses import HeldLosses, LossKind, find_run_losses

#: `PROBE_STRICT=1`: every guarded SDK call raises as it did before the guard (Probe's own tests set it).
STRICT_ENV = "PROBE_STRICT"
#: Set on a guarded wrapper, so the guard-rail test can tell a guarded entry point from one that is not.
GUARDED_ATTR = "__probe_guarded__"
#: Set on a method whose ``**kw`` goes on to another call (`mark_forwarder`): the names that call takes, or their reader.
_FORWARDS_ATTR = "__probe_forwards__"
#: How every guard warning ends: one warning per kind, the rest counted.
_LATER_UNSHOWN = "later failures here are counted, not shown"
#: Set on an exception the guard already decided stops the run: every guard it passes through re-raises it.
_STOPS_ATTR = "_probe_stops_run"
#: The CLI: an agent reads its errors there, so nothing it calls is guarded (Revision 5).
_is_raising_here: contextvars.ContextVar[bool] = contextvars.ContextVar("probe_guard_raising", default=False)
#: Inside a guarded call, the outermost one's name: a guarded call it makes raises to it, so only that one decides.
_is_inside: contextvars.ContextVar[str] = contextvars.ContextVar("probe_guard_inside", default="")
#: Set on an exception the caller's own code raised inside a guarded call (its iterable, its callback): never Probe's.
_CALLERS_OWN_ATTR = "_probe_callers_own"


def is_strict() -> bool:
    """Whether guarded SDK calls raise: `PROBE_STRICT=1`, or inside the CLI (`keep_raising`)."""
    if _is_raising_here.get():
        return True
    return os.environ.get(STRICT_ENV, "").strip().lower() in ("1", "true", "yes", "on")


@contextlib.contextmanager
def keep_raising() -> Iterator[None]:
    """Guarded SDK calls made inside raise as before: the CLI's commands, whose errors an agent reads."""
    token = _is_raising_here.set(True)
    try:
        yield
    finally:
        _is_raising_here.reset(token)


def _is_unsent(exc: BaseException) -> bool:
    return getattr(exc, "status", None) is None


def _is_sent(exc: BaseException) -> bool:
    return not _is_unsent(exc)


def _is_missing_project(exc: BaseException) -> bool:
    """By the error's kind, never its words: Probe found no project by this ref, the one it names is in the trash, or
    a new project slug was refused as a near miss of another (never created, so there is none)."""
    if isinstance(exc, errors.NearMissSlug):
        return exc.kind == "project"
    return isinstance(exc, errors.ProjectNotFound) or getattr(exc, "in_trash_kind", None) == "project"


def _matches_any(exc: BaseException) -> bool:
    return True


@dataclass(frozen=True)
class Critical:
    """One `CRITICAL` entry: a Probe problem that meets all three conditions of the bar (DESIGN.md), so it stops the
    run. ``is_creating_only``: it meets condition 3 (stopping costs less than continuing) only while the run is being
    created, before anything trained."""

    name: str
    error: type[BaseException]
    is_creating_only: bool = True
    matches: Callable[[BaseException], bool] = field(default=_matches_any, compare=False)

    def covers(self, exc: BaseException, *, is_creating: bool) -> bool:
        if not isinstance(exc, self.error) or (self.is_creating_only and not is_creating):
            return False
        return self.matches(exc)


#: The only Probe problems that stop a run (D31). Adding one needs its row in DESIGN.md and a test.
CRITICAL: tuple[Critical, ...] = (
    Critical("no key", errors.AuthError, matches=_is_unsent),
    Critical("key refused", errors.AuthError, matches=_is_sent),
    Critical("no access", errors.ScopeError),
    Critical("no project named", errors.ProjectRequired),
    Critical("attach by argument", errors.CannotAttachByArgument),
    Critical("project not found", errors.RosError, matches=_is_missing_project),
    Critical("client too old", errors.ClientTooOldError),
    Critical("nowhere to save", errors.ProbeCannotRecord),
)


def find_critical(exc: BaseException, *, is_creating: bool) -> Critical | None:
    """The `CRITICAL` entry ``exc`` meets, or None (a warning, and the run goes on)."""
    return next((entry for entry in CRITICAL if entry.covers(exc, is_creating=is_creating)), None)


def stop_run(exc: BaseException) -> BaseException:
    """Mark ``exc`` as stopping the run, so every guard it passes through on the way out re-raises it. This computer's
    own refused login says how to sign in again: the script ends on this message."""
    with contextlib.suppress(Exception):
        setattr(exc, _STOPS_ATTR, True)
        line = getattr(exc, "sign_in_again", None)
        if line and line not in str(exc):
            exc.args = (f"{str(exc).rstrip('. ')}. {line}", *exc.args[1:])
    return exc


def is_stopping(exc: BaseException) -> bool:
    return bool(getattr(exc, _STOPS_ATTR, False))


def stop_if_critical(exc: BaseException) -> None:
    """At a run's create (`probe.init`, `run.child`), however deep inside other guards: mark a `CRITICAL` ``exc`` to
    stop the run, so a guard outside that judges mid-run (an adapter's `Guard.call`) still re-raises it."""
    if isinstance(exc, Exception) and find_critical(exc, is_creating=True) is not None:
        stop_run(exc)


def mark_callers_own(exc: BaseException) -> BaseException:
    """Mark ``exc`` as raised by the caller's own code (its iterable, its callback), so no guard swallows it (D32)."""
    with contextlib.suppress(Exception):
        setattr(exc, _CALLERS_OWN_ATTR, True)
    return exc


def iter_callers(items: Any) -> Iterator[Any]:
    """``items``, iterated; what the caller's own iterator raises passes every guard (`mark_callers_own`)."""
    iterator = iter(items)  # not iterable: an argument Probe cannot use, which the guard judges as ever
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            return
        except Exception as exc:
            raise mark_callers_own(exc)
        yield item


def is_inside_guard() -> bool:
    return _is_inside.get()


def enter_guard(what: str) -> contextvars.Token[str] | None:
    """Enter a guarded call written inline (`probe.init`): a token when it is the outermost one, which decides, and
    None inside another, which it raises to. Pair with `leave_guard`."""
    return None if _is_inside.get() else _is_inside.set(what)


def leave_guard(token: contextvars.Token[str] | None) -> None:
    if token is not None:
        _is_inside.reset(token)


@contextlib.contextmanager
def raise_to_caller(what: str) -> Iterator[None]:
    """Guarded SDK calls made inside raise to the code around them, on any thread: Probe's own code that handles their
    errors itself (a file it hands to the outbox when the upload raised, a command it answers `refused`)."""
    token = _is_inside.set(_is_inside.get() or what)
    try:
        yield
    finally:
        _is_inside.reset(token)


class Guard:
    """Fail open: a call that raises warns once per ``what``, is counted on the run's `run.losses` (kind
    `recordings`, detail "<subject> could not record <what>"; held until `bind`), and returns its fallback.

    Never swallowed: Ctrl-C, `SystemExit`, `MemoryError`, a `CRITICAL` problem, and (``should_obey_strict``) anything
    under `PROBE_STRICT=1` or in the CLI. An adapter's hook guard ignores strict: its hooks never raised before."""

    def __init__(
        self,
        adapter: str,
        *,
        what_continues: str = "training",
        cost: str = "the run's capture will answer 'no'",
        subject: str | None = None,
        should_obey_strict: bool = False,
    ) -> None:
        self.adapter = adapter
        #: What a warning promises keeps running: training, or a Harbor eval job.
        self.what_continues = what_continues
        self.cost = cost
        self.subject = subject or f"the {adapter} adapter"
        self.should_obey_strict = should_obey_strict
        self.failures = 0
        self.losses = HeldLosses()
        self._warned: set[str] = set()
        self._warned_lock = threading.RLock()

    def bind(self, run: Any) -> None:
        """Count this guard's failures, earlier ones included, on ``run``'s losses (its close reads them)."""
        self.losses.bind(run)

    def call(self, what: str, function: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        token = _is_inside.set(_is_inside.get() or what)
        try:
            return function(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 -- fail open: a Probe error never stops training
            if not self.should_swallow(exc):
                raise
            self.record_failure(what, exc)
            return None
        finally:
            _is_inside.reset(token)

    async def call_async(self, what: str, function: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        token = _is_inside.set(_is_inside.get() or what)
        try:
            return await function(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 -- fail open
            if not self.should_swallow(exc):
                raise
            self.record_failure(what, exc)
            return None
        finally:
            _is_inside.reset(token)

    def should_swallow(self, exc: BaseException, *, is_creating: bool = False) -> bool:
        """Whether ``exc`` is warned about and dropped; a `CRITICAL` one is marked to stop the run on its way out."""
        if not isinstance(exc, Exception) or isinstance(exc, MemoryError) or is_stopping(exc):
            return False
        if getattr(exc, _CALLERS_OWN_ATTR, False):
            return False  # the caller's own code failed: it reaches the caller unchanged (D32)
        if find_critical(exc, is_creating=is_creating) is not None:
            stop_run(exc)
            return False
        return not (self.should_obey_strict and is_strict())

    def count_failure(self, what: str, run: Any = None) -> str:
        """Count one failure of ``what`` (on ``run``'s losses when named, else this guard's), unwarned: for a caller
        that says it in its own words. The loss's detail."""
        self.failures += 1
        detail = f"{self.subject} could not record {what}"
        losses = find_run_losses(run) if run is not None else None
        (losses or self.losses).add(LossKind.RECORDINGS, 1, detail)
        return detail

    def record_failure(self, what: str, exc: BaseException, run: Any = None, *, stacklevel: int = 2) -> None:
        """Count the failure (on ``run``'s losses when named, else this guard's) and warn once per ``what``.
        ``stacklevel`` reaches the script's line from here (a guarded wrapper's frame is skipped)."""
        detail = self.count_failure(what, run)
        with self._warned_lock:  # reserved under the lock, warned outside it: two threads never both warn
            if what in self._warned:
                return
            self._warned.add(what)
        said = _describe_error(exc)
        if isinstance(exc, errors.PlainRefusal):
            # One sentence: what failed, the refusal as it is, what goes on. Inside "(ValueError: ...)" a refusal's
            # last words ran into the `)`, and as four sentences it read as four messages (G18).
            text = f"probe: {detail} because {said.rstrip('.')}; {self.what_continues} continues, and {_LATER_UNSHOWN}."
            _diagnostics.warn(text, stacklevel=stacklevel)
            return
        text = f"probe: {detail} ({type(exc).__name__}: {said}); {self.what_continues} continues, and {self.cost}."
        _diagnostics.warn(f"{text} {_LATER_UNSHOWN[:1].upper()}{_LATER_UNSHOWN[1:]}.", stacklevel=stacklevel)


def _describe_error(exc: BaseException) -> str:
    """``str(exc)``, never raising: a raising ``__str__`` must not reach training from the warning about it."""
    try:
        return str(exc)
    except Exception:  # noqa: BLE001
        return _diagnostics.describe(exc)


def _call_fallback(fallback: Callable[..., Any] | None, *args: Any, **kwargs: Any) -> Any:
    """What a guarded call returns once it failed: ``fallback(...)``, else None (also when the fallback raises)."""
    if fallback is None:
        return None
    try:
        return fallback(*args, **kwargs)
    except Exception:  # noqa: BLE001 -- the failure was counted and warned about; the script goes on
        return None


#: The guard of the SDK's own entry points: `probe.*` writes, `Run`, `TimelineEventHandle`, context managers, exit hooks.
SDK_GUARD = Guard("sdk", subject="Probe", cost="that call recorded nothing", should_obey_strict=True)


def run_guarded(
    what: str,
    call: Callable[[], Any],
    *,
    fallback: Callable[[], Any] | None = None,
    is_creating: bool = False,
    guard: Guard | None = None,
    run: Callable[[], Any] | None = None,
) -> Any:
    """``call()``, guarded: a failure below the bar warns and returns ``fallback()`` (None without one). Inside
    another guarded call it raises to that one, so Probe's own code keeps its errors and only the entry point the
    script called decides. ``run``: the run its failure counts on."""
    if _is_inside.get():
        return _call_nested(call, (), {}, is_creating=is_creating)
    token = _is_inside.set(what)
    try:
        return call()
    except Exception as exc:  # noqa: BLE001 -- fail open: a Probe error never stops training
        chosen = guard or SDK_GUARD
        if not chosen.should_swallow(exc, is_creating=is_creating):
            raise
        chosen.record_failure(what, exc, run=_find_run(run))
        return _call_fallback(fallback)
    finally:
        _is_inside.reset(token)


def _find_run(run: Callable[[], Any] | None) -> Any:
    if run is None:
        return None
    try:
        return run()
    except Exception:  # noqa: BLE001 -- the count is best-effort; the warning still goes out
        return None


def mark_guarded(function: Callable[..., Any]) -> Callable[..., Any]:
    """Mark ``function`` as a guarded entry point that guards itself (with `run_guarded`)."""
    setattr(function, GUARDED_ATTR, True)
    return function


def mark_forwarder(
    keywords: Collection[str] | Callable[..., Collection[str] | None],
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Mark a method whose ``**kw`` goes on to another call: its guard drops, before the call, every keyword neither
    the method nor that call takes (Revision 5). ``keywords``: those names, or what reads them from the call's
    arguments (a target chosen per call); None from it (a target it cannot read) drops nothing."""

    def mark(function: Callable[..., Any]) -> Callable[..., Any]:
        setattr(function, _FORWARDS_ATTR, keywords)
        return function

    return mark


def guard_function(
    what: str,
    *,
    fallback: Callable[..., Any] | None = None,
    is_creating: bool = False,
    guard: Guard | None = None,
    run_of: Callable[..., Any] | None = None,
    raises_for: Callable[..., bool] | None = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorate one SDK entry point with `run_guarded`. ``fallback``, ``run_of`` and ``raises_for`` take the call's
    arguments; ``raises_for`` true (an integration built with ``strict=True``) runs it unguarded."""

    def wrap(function: Callable[..., Any]) -> Callable[..., Any]:
        chosen = guard or SDK_GUARD
        keywords = _get_accepted_keywords(function) if chosen.should_obey_strict else None
        needed = _get_needed(function)

        # One frame, the call inline: a warning's stacklevel inside reaches one frame further than before.
        @functools.wraps(function)
        def call_guarded(*args: Any, **kwargs: Any) -> Any:
            if raises_for is not None and raises_for(*args, **kwargs):
                return function(*args, **kwargs)
            outer = _is_inside.get()
            if keywords is not None and kwargs:
                # Decided before the call, which then runs once: never retried after a partial write (Revision 5).
                known = keywords(*args, **kwargs) if callable(keywords) else keywords
                if known is not None and not kwargs.keys() <= known:
                    from .arguments import drop_unknown_arguments

                    drop_unknown_arguments(outer or what, kwargs, known)
            if outer:
                return _call_nested(function, args, kwargs, is_creating=is_creating)
            token = _is_inside.set(what)
            try:
                while True:
                    try:
                        return function(*args, **kwargs)
                    except Exception as exc:  # noqa: BLE001 -- a value refused before anything was sent: dropped
                        if is_creating:
                            stop_if_critical(exc)
                        if not _should_retry_without(what, kwargs, exc, chosen, needed):
                            raise
            except Exception as exc:  # noqa: BLE001 -- fail open: a Probe error never stops training
                if not chosen.should_swallow(exc, is_creating=is_creating):
                    raise
                chosen.record_failure(what, exc, run=_find_run(
                    (lambda: run_of(*args, **kwargs)) if run_of is not None else None
                ))
                return _call_fallback(fallback, *args, **kwargs)
            finally:
                _is_inside.reset(token)

        _diagnostics.skip_frames_of(call_guarded.__code__)
        return mark_guarded(call_guarded)

    return wrap


def _call_nested(function: Callable[..., Any], args: tuple, kwargs: dict, *, is_creating: bool) -> Any:
    """A guarded call inside another: it raises to that one, a `CRITICAL` problem at a create marked to stop."""
    if not is_creating:
        return function(*args, **kwargs)
    try:
        return function(*args, **kwargs)
    except Exception as exc:
        stop_if_critical(exc)
        raise


def get_keywords(function: Callable[..., Any]) -> frozenset[str] | None:
    """The keyword names ``function`` takes, or None when it takes any (``**kw``) or cannot be read."""
    try:
        parameters = inspect.signature(function).parameters.values()
    except (TypeError, ValueError):
        return None
    if any(parameter.kind is inspect.Parameter.VAR_KEYWORD for parameter in parameters):
        return None
    return _get_named(parameters)


def _get_named(parameters: Any) -> frozenset[str]:
    return frozenset(p.name for p in parameters if p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY))


def _get_needed(function: Callable[..., Any]) -> frozenset[str]:
    """The names ``function`` cannot be called without."""
    try:
        parameters = inspect.signature(function).parameters.values()
    except (TypeError, ValueError):
        return frozenset()
    return _get_named(p for p in parameters if p.default is p.empty)


def _get_accepted_keywords(function: Callable[..., Any]) -> Any:
    """What the guard drops against: ``function``'s keyword names; for a forwarder (`mark_forwarder`) its own and its
    target's, as a reader of the call's arguments when the target is chosen per call. None: it takes any."""
    named = get_keywords(function)
    forwarded = getattr(function, _FORWARDS_ATTR, None)
    if named is not None or forwarded is None:
        return named
    try:
        own = _get_named(inspect.signature(function).parameters.values())
    except (TypeError, ValueError):
        return None
    if not callable(forwarded):
        return own | frozenset(forwarded)
    return functools.partial(_join_forwarded, own, forwarded)


def _join_forwarded(own: frozenset[str], read_target: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """A forwarder's own keyword names and its target's for this call, or None when the target cannot be read."""
    try:
        target = read_target(*args, **kwargs)
    except Exception:  # noqa: BLE001 -- unread: nothing is dropped, and the call decides as before
        return None
    return None if target is None else own | frozenset(target)


def _should_retry_without(what: str, kwargs: dict, exc: Exception, chosen: Guard, needed: Collection[str]) -> bool:
    """Whether a keyword argument refused before anything was sent (`errors.BadArgument`) caused ``exc`` and is now
    dropped from ``kwargs`` with a warning (Revision 5): the call runs again without it. Only for guards that obey
    `PROBE_STRICT`, and never one the call needs (``needed``)."""
    if not chosen.should_obey_strict or not kwargs or is_stopping(exc) or getattr(exc, "argument", None) in needed:
        return False
    from .arguments import drop_bad_argument

    return drop_bad_argument(what, kwargs, exc)


def _is_public_method(name: str) -> bool:
    return not name.startswith("_") or name in ("__enter__", "__exit__")


def guard_methods(
    cls: type,
    *,
    prefix: str,
    skip: frozenset[str] = frozenset(),
    fallbacks: Mapping[str, Callable[..., Any]] | None = None,
    creating: frozenset[str] = frozenset(),
    guard: Guard | None = None,
    run_of: Callable[..., Any] | None = None,
    raises_for: Callable[..., bool] | None = None,
    include: Callable[[str], bool] = _is_public_method,
) -> type:
    """Guard every public method ``cls`` defines itself (and its context-manager enter and exit), but ``skip``.
    ``__exit__`` falls back to None, never True, so the block's own exception still propagates."""
    for name, value in list(vars(cls).items()):
        if name in skip or not include(name) or not inspect.isfunction(value) or getattr(value, GUARDED_ATTR, False):
            continue
        setattr(cls, name, guard_function(
            f"{prefix}.{name}", fallback=(fallbacks or {}).get(name), is_creating=name in creating, guard=guard,
            run_of=run_of, raises_for=raises_for,
        )(value))
    return cls


def is_guarded(function: Any) -> bool:
    return bool(getattr(function, GUARDED_ATTR, False))


def is_hook_name(name: str) -> bool:
    """A framework callback's hook (`on_train_begin`, `on_fit_end`): what an integration's callback class guards."""
    return name.startswith("on_")


def _is_strict_integration(integration: Any, *_args: Any, **_kwargs: Any) -> bool:
    return bool(getattr(integration, "_strict", False))


def _get_integration_run(integration: Any, *_args: Any, **_kwargs: Any) -> Any:
    return getattr(integration, "_run", None)


def guard_hooks(cls: type, guard: Guard, *, include: Callable[[str], bool] = is_hook_name) -> type:
    """Guard every hook of an integration's callback class (D32: a callback is Probe's work, never the training
    step). Failures count on its ``_run``; one built with ``strict=True`` raises as before."""
    return guard_methods(
        cls, prefix=cls.__name__, guard=guard, include=include, run_of=_get_integration_run,
        raises_for=_is_strict_integration,
    )
