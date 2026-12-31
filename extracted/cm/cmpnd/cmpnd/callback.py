"""DSPy callback implementation for cmpnd observability."""

from __future__ import annotations

import contextvars
import dataclasses
import logging
import math
import re
import weakref
from collections.abc import Mapping
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from cmpnd_ingest import process_local
from cmpnd_ingest.json_value import JsonObject
from cmpnd_ingest.program_names import ProgramName
from cmpnd_ingest.protocols import TraceSink
from cmpnd_ingest.span_context import ExportContext, SpanContext
from cmpnd_ingest.trace_records import ClosedSpan

from . import (
    _runtime_tools,
    configuration,
    context,
    eval_handler,
    exporter,
    field_types,
    helpers,
    identity,
    models,
    program_naming,
    references,
)
from . import labels as trace_labels
from .trace_lifecycle import OpenSpan, StartedTrace, TraceDraft, submit

logger = logging.getLogger(__name__)

# The interpreter tool-call frame active in the current execution context. A real
# dspy.Tool fires on_tool_start synchronously inside the interpreter's invoke_tool,
# so it reads this to mark its enclosing frame — per-thread and per-async-task,
# unlike a callback-wide stack, so two RLM runs on different threads (e.g. under
# dspy.Evaluate) cannot mark each other's frame. Default None means no interpreter
# tool call is in scope, so an ordinary dspy.Tool (a ReAct action) marks nothing.
_current_interpreter_tool_frame: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "cmpnd_interpreter_tool_frame", default=None
)


# The DSPy settings key that carries the name of the program a client is running.
# ``cmpnd.Client`` sets it with ``dspy.context`` around a call, so it reaches the
# threads DSPy starts for evaluation and parallel work, and the callback stamps it on
# the trace it creates for the call. None means the call declares no program.
DECLARED_PROGRAM_SETTING = "cmpnd_declared_program"


def _declared_program_name() -> str | None:
    """The program name the current call declares, read from DSPy's settings."""
    import dspy

    name = dspy.settings.get(DECLARED_PROGRAM_SETTING)
    return name if isinstance(name, str) else None


# Set once the process has warned that a program has no name, so the warning appears
# once per process, whichever callback records the trace.
_warned_unnamed = False


def _warn_once_about_generated_name(trace: TraceDraft) -> None:
    """Warn the first time a trace in this process goes to a program under a generated name."""
    global _warned_unnamed
    if _warned_unnamed or trace.generated_name is None:
        return
    _warned_unnamed = True
    logger.warning(
        "cmpnd: this program has no name, so its traces go to the program named %r, a name cmpnd generated from "
        "its class and its signature, and only a named program deploys. Add the line "
        '@cmpnd.program("<name>") above its class, or wrap it as cmpnd.Program(name, module=..., lm=...), and run it '
        "through a cmpnd.Client, and its traces go to the program with that name. "
        "This warning appears once per process.",
        trace.generated_name,
    )


def trace_id(prediction: Any) -> str | None:
    """Return the cmpnd trace id for a prediction returned by an instrumented program.

    When ``CmpndCallback`` is installed (e.g. via :func:`cmpnd.auto_instrument`),
    the root call stamps the returned ``dspy.Prediction`` with its platform trace
    id. This accessor reads it back::

        pred = program(question="What is 2+2?")
        cmpnd.trace_id(pred)   # "a1b2c3d4-..." — the trace id for this run

    Use it to correlate a prediction with its trace, e.g. to attach feedback via
    ``PATCH /api/v1/traces/{cmpnd.trace_id(pred)}/labels``.

    Returns ``None`` if the prediction was not produced under an instrumented
    root call (nothing stamped it).
    """
    return getattr(prediction, "_cmpnd_trace_id", None)


# Lazy import dspy to avoid import errors if not installed
_dspy = None
_BaseCallback = None


def _get_dspy():
    """Lazy import of dspy module."""
    global _dspy, _BaseCallback
    if _dspy is None:
        try:
            import dspy
            from dspy.utils.callback import BaseCallback

            _dspy = dspy
            _BaseCallback = BaseCallback
        except ImportError as e:
            raise ImportError("dspy is required for CmpndCallback. Install with: pip install dspy") from e
    return _dspy, _BaseCallback


# Hook names already reported as unhandled, so the debug line below is one per
# hook rather than one per dispatch.
_reported_unhandled_hooks: set[str] = set()


def _positional_only(inputs: Any) -> bool:
    """Whether hook inputs are the bare ``(*args, **kwargs)`` form of a wrapper.

    ``with_callbacks`` reports a call's inputs with ``inspect.getcallargs``, so a
    wrapper around another wrapper reports ``{"args": [...], "kwargs": {}}``
    rather than the method's named parameters.
    """
    return isinstance(inputs, dict) and bool(inputs) and set(inputs) <= {"args", "kwargs"}


def _ignore_hook(*_args: Any, **_kwargs: Any) -> None:
    """Stand in for a DSPy callback hook cmpnd does not instrument.

    DSPy invokes a start hook as ``(call_id=, instance=, inputs=)`` and an end
    hook as ``(call_id=, outputs=, exception=)``; accepting anything keeps this
    correct for whatever shape a later hook takes.
    """


def _dspy_declares_hook(name: str) -> bool:
    """Report whether the installed DSPy declares ``name`` on ``BaseCallback``.

    Asking DSPy rather than matching a name pattern is what keeps the fallback
    in :meth:`CmpndCallback.__getattr__` narrow: it absorbs the hooks DSPy
    actually dispatches and nothing else. When dspy is absent the answer is no
    — nothing is dispatching callbacks in that case.
    """
    try:
        _, base = _get_dspy()
    except ImportError:
        return False
    return callable(getattr(base, name, None))


def _usage_field(usage: Any, key: str) -> Any:
    """Read ``key`` off a usage block, whichever kind of object it is.

    A usage block reaches us as a plain dict (DSPy's legacy history stores
    ``dict(response.usage)``), as a LiteLLM usage object that also answers
    ``.get``, or as DSPy's typed ``LMUsage`` pydantic model, which answers only
    attribute access. All three have to work, so all three are tried.
    """
    if usage is None:
        return None
    if isinstance(usage, dict):
        return usage.get(key)
    getter = getattr(usage, "get", None)
    if callable(getter):
        try:
            return getter(key)
        except (TypeError, KeyError):
            pass
    return getattr(usage, key, None)


def _usage_detail(usage: Any, container: str, key: str) -> Any:
    """Read ``container.key`` off a usage block's nested detail object.

    The detail blocks (``prompt_tokens_details`` and its Responses-API twin)
    arrive as a dict or as a small object depending on the provider and the
    LiteLLM version, so both are read.
    """
    details = _usage_field(usage, container)
    if isinstance(details, dict):
        return details.get(key)
    if details is None:
        return None
    return getattr(details, key, None)


def _reported_count(*candidates: Any) -> int | None:
    """Reduce one count's several spellings to the number the provider reported.

    Returns the first nonzero spelling; ``0`` when a spelling reported zero and
    no other reported a count; ``None`` when no spelling reported at all. The
    distinction is the point: a provider that says nothing about reasoning
    tokens and one that reports none of them are different facts. Absent is not
    zero, and the two stay apart all the way to the UI — a count nobody measured
    must never be presented as one that was.

    Preferring a nonzero spelling over an earlier zero is what makes the
    Anthropic pair work: LiteLLM fills ``prompt_tokens_details.cached_tokens``
    with a 0 alongside a populated native ``cache_read_input_tokens``.
    """
    saw_zero = False
    for candidate in candidates:
        if candidate is None:
            continue
        try:
            value = int(candidate)
        except (TypeError, ValueError):
            continue
        if value:
            return value
        saw_zero = True
    return 0 if saw_zero else None


def _normalize_usage(usage: Any) -> dict[str, int | None]:
    """Normalize any usage block DSPy can hand us into cmpnd's span counts.

    The one place the SDK reads a provider's usage, because there are three
    shapes and reading them at each call site is what recorded zero prompt and
    completion tokens on every Responses-API span, next to a nonzero total:

    * **chat raw** — ``prompt_tokens`` / ``completion_tokens`` /
      ``total_tokens``, ``prompt_tokens_details.cached_tokens``,
      ``completion_tokens_details.reasoning_tokens``.
    * **Responses raw** — ``input_tokens`` / ``output_tokens`` /
      ``total_tokens``, ``input_tokens_details.cached_tokens``,
      ``output_tokens_details.reasoning_tokens``. A stock ``dspy.LM`` routes
      through the legacy contract, whose history entry stores the provider's
      block verbatim, so this shape arrives unnormalized.
    * **DSPy typed ``LMUsage``** — fills both name pairs and carries top-level
      ``reasoning_tokens`` / ``cache_read_tokens`` / ``cache_write_tokens``.

    Anthropic's native ``cache_read_input_tokens`` and
    ``cache_creation_input_tokens`` ride along on the raw paths.

    ``prompt_tokens``, ``completion_tokens``, ``total_tokens`` and
    ``cached_prompt_tokens`` come back as counts (0 when unreported — the
    columns behind them are ``NOT NULL``). ``reasoning_tokens`` and
    ``cache_write_tokens`` come back as ``None`` when the provider said nothing.
    """
    evidence = _normalize_usage_evidence(usage)
    prompt = evidence["prompt_tokens"]
    completion = evidence["completion_tokens"]
    total = evidence["total_tokens"]
    if total is None and (prompt is not None or completion is not None):
        # The legacy span projection has always derived a total. The evidence
        # object keeps an omitted total as null and preserves the raw block.
        total = (prompt or 0) + (completion or 0)

    return {
        "prompt_tokens": prompt or 0,
        "completion_tokens": completion or 0,
        "total_tokens": total or 0,
        "cached_prompt_tokens": evidence["cache_read_tokens"] or 0,
        "reasoning_tokens": evidence["reasoning_tokens"],
        "cache_write_tokens": evidence["cache_write_tokens"],
    }


def _normalize_usage_evidence(usage: Any) -> dict[str, int | None]:
    """Normalize queryable counters without flattening absence into zero."""
    prompt = _reported_count(
        _usage_field(usage, "prompt_tokens"),
        _usage_field(usage, "input_tokens"),
    )
    completion = _reported_count(
        _usage_field(usage, "completion_tokens"),
        _usage_field(usage, "output_tokens"),
    )
    total = _reported_count(_usage_field(usage, "total_tokens"))
    cached = _reported_count(
        _usage_detail(usage, "prompt_tokens_details", "cached_tokens"),
        _usage_detail(usage, "input_tokens_details", "cached_tokens"),
        _usage_field(usage, "cache_read_tokens"),
        _usage_field(usage, "cache_read_input_tokens"),
    )
    reasoning = _reported_count(
        _usage_detail(usage, "completion_tokens_details", "reasoning_tokens"),
        _usage_detail(usage, "output_tokens_details", "reasoning_tokens"),
        _usage_field(usage, "reasoning_tokens"),
    )
    cache_write = _reported_count(
        _usage_field(usage, "cache_write_tokens"),
        _usage_field(usage, "cache_creation_input_tokens"),
        _usage_detail(usage, "prompt_tokens_details", "cache_creation_tokens"),
        _usage_detail(usage, "prompt_tokens_details", "cache_write_tokens"),
    )
    cache_write_5m = _reported_count(
        _usage_detail(usage, "cache_creation", "ephemeral_5m_input_tokens"),
        _usage_detail(usage, "cache_creation_token_details", "ephemeral_5m_input_tokens"),
    )
    cache_write_1h = _reported_count(
        _usage_detail(usage, "cache_creation", "ephemeral_1h_input_tokens"),
        _usage_detail(usage, "cache_creation_token_details", "ephemeral_1h_input_tokens"),
    )
    audio_prompt = _reported_count(
        _usage_detail(usage, "prompt_tokens_details", "audio_tokens"),
        _usage_detail(usage, "input_tokens_details", "audio_tokens"),
        _usage_field(usage, "input_audio_tokens"),
        _usage_field(usage, "audio_prompt_tokens"),
    )
    audio_completion = _reported_count(
        _usage_detail(usage, "completion_tokens_details", "audio_tokens"),
        _usage_detail(usage, "output_tokens_details", "audio_tokens"),
        _usage_field(usage, "output_audio_tokens"),
        _usage_field(usage, "audio_completion_tokens"),
    )

    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
        "cache_read_tokens": cached,
        "reasoning_tokens": reasoning,
        "cache_write_tokens": cache_write,
        "cache_write_5m_tokens": cache_write_5m,
        "cache_write_1h_tokens": cache_write_1h,
        "audio_prompt_tokens": audio_prompt,
        "audio_completion_tokens": audio_completion,
    }


_MISSING = object()


def _value_field(value: Any, key: str) -> Any:
    """Read a field from a mapping, DSPy model, or response object."""
    if value is None:
        return None
    if isinstance(value, dict):
        return value.get(key)
    getter = getattr(value, "get", None)
    if callable(getter):
        try:
            found = getter(key, _MISSING)
        except TypeError:
            try:
                found = getter(key)
            except (KeyError, TypeError):
                found = _MISSING
        if found is not _MISSING:
            return found
    return getattr(value, key, None)


def _text_field(value: Any, key: str) -> str | None:
    found = _value_field(value, key)
    if isinstance(found, str) and found:
        return found
    return None


def _bool_field(value: Any, key: str) -> bool | None:
    found = _value_field(value, key)
    return found if isinstance(found, bool) else None


def _present_field(value: Any, key: str) -> tuple[bool, Any]:
    """Read a field while preserving whether the object declared it."""
    if isinstance(value, dict):
        return key in value, value.get(key)
    model_fields = getattr(type(value), "model_fields", None)
    if isinstance(model_fields, dict) and key in model_fields:
        return True, getattr(value, key, None)
    values = getattr(value, "__dict__", None)
    if isinstance(values, dict) and key in values:
        return True, values.get(key)
    return False, None


def _usage_reported(usage: Any) -> bool:
    """Whether a usage value reports anything.

    An empty mapping counts as nothing. DSPy >= 3.4 writes ``usage={}`` for a
    call its own cache answered, and a reported zero is a mapping of zeros,
    never an empty one.
    """
    return usage is not None and not (isinstance(usage, Mapping) and not usage)


def _history_tail(instance: Any) -> Any:
    """The newest entry in ``instance``'s history, or None when it has none."""
    try:
        history = getattr(instance, "history", None)
        return history[-1] if history else None
    except (IndexError, KeyError, TypeError):
        return None


class _HistoryClaims:
    """Finds the history entry DSPy recorded for an LM call, and claims it.

    DSPy records an entry only for a call that succeeds, and not at all when
    ``disable_history`` is set or ``max_history_size`` is 0. Calls on one LM can
    overlap, as in a threaded ``Evaluate`` or ``dspy.Parallel``, so the newest
    entry may be another call's. A call looks only at the entries added since it
    started, stopping at the entry that was newest then. At ``max_history_size``
    DSPy may have dropped that entry, and then the call looks at the whole
    history.

    Most entries hold the very object their call returned: ``outputs`` for a
    call that returns outputs, and ``response`` for one that returns a response
    (DSPy 3.3 through 3.5). Two clients return a copy instead, so only the
    entry's content ties it to its call:

    * a DSPy 3.3 ``typed_lm`` LM called for legacy outputs returns
      ``response.to_legacy_outputs()``, a list built on each read, as is the
      ``outputs`` its typed entry derives;
    * a decision client (DSPy's ``TypeSafe``) returns a copy of the
      ``answers`` in the response its entry holds a copy of.

    Such a call takes the oldest unclaimed entry whose content equals what it
    returned. Each entry is read by at most one call, so usage and cost are
    never counted twice: overlapping calls that returned equal content each
    take a distinct entry, though possibly each other's.

    Claims are kept per LM instance for as long as their entries stay in its
    history. Holding the claimed entries keeps their ids from being reused, and
    the claims of an LM are dropped when the LM or this store is collected.
    Calls end on many threads, so one lock guards the claims. It is a
    process-local lock: a fork keeps only the forking thread, so a child builds
    its own lock rather than wait on one a parent's thread held at the fork.
    """

    def __init__(self) -> None:
        self._lock = process_local.Lock()
        self._claimed: dict[int, list[Any]] = {}

    def claim(self, instance: Any, tail_at_start: Any, outputs: Any) -> Any:
        """Claim and return the entry this call recorded, or None when none is found."""
        if outputs is None:
            return None
        with self._lock:
            try:
                entries = list(getattr(instance, "history", None) or ())
            except TypeError:
                return None
            key = id(instance)
            if key not in self._claimed:
                self._forget_when_collected(instance, key)
            live = {id(entry) for entry in entries}
            claimed = [entry for entry in self._claimed.get(key, ()) if id(entry) in live]
            taken = {id(entry) for entry in claimed}
            own: list[Any] = []
            for entry in reversed(entries):
                if entry is tail_at_start:
                    break
                if id(entry) not in taken:
                    own.append(entry)
            found = next(
                (e for e in own if _value_field(e, "outputs") is outputs or _value_field(e, "response") is outputs),
                None,
            )
            if found is None:
                found = next((e for e in reversed(own) if _returned_equal(e, outputs)), None)
            if found is not None:
                claimed.append(found)
            self._claimed[key] = claimed
            return found

    def _forget_when_collected(self, instance: Any, key: int) -> None:
        # The finalizer runs before the id can name another object. It takes no
        # lock: a collection can run it on a thread that holds the lock. It holds
        # this store only weakly, because an LM can outlive the client whose
        # callback owns the store, and the store's claims go with the store.
        try:
            weakref.finalize(instance, _forget_claims, weakref.ref(self), key)
        except TypeError:
            pass  # An LM that takes no weak reference keeps its claims, bounded by its history.


def _forget_claims(store: weakref.ref[_HistoryClaims], key: int) -> None:
    """Drop the claims ``store`` holds for the LM keyed ``key``, if the store still exists."""
    claims = store()
    if claims is not None:
        claims._claimed.pop(key, None)


def _returned_equal(entry: Any, outputs: Any) -> bool:
    """Whether ``entry`` records a call that returned content equal to ``outputs``."""
    response = _value_field(entry, "response")
    try:
        return (
            _value_field(entry, "outputs") == outputs
            or response == outputs
            or _value_field(response, "answers") == outputs
        )
    except Exception:  # noqa: BLE001 - a provider object's __eq__ may raise; it then matches nothing
        return False


def _history_usage(entry: Any) -> tuple[bool, Any]:
    """Return whether history carried usage and the value it carried."""
    response = _value_field(entry, "response")
    response_declares_usage, response_usage = _present_field(response, "usage")
    if response_declares_usage:
        return _usage_reported(response_usage), response_usage
    if isinstance(entry, dict):
        usage = entry.get("usage")
        return _usage_reported(usage), usage
    usage = _value_field(entry, "usage")
    return _usage_reported(usage), usage


#: The amounts serve accepts as a provider cost: a positional decimal of at
#: most thirty digits on each side of the point.
_PROVIDER_COST = re.compile(r"[0-9]{1,30}(\.[0-9]{1,30})?")


def _resolved_provider(instance: Any, response: Any) -> str | None:
    """The provider that answered the call, as the call's route names it.

    LiteLLM records the provider it resolved on DSPy 3.3's response. DSPy >= 3.4
    keeps no LiteLLM metadata but the cost, so the provider is the one the LM's
    configuration names: an explicit ``custom_llm_provider``, else the model
    string's prefix, which both DSPy and LiteLLM resolve the route from.
    """
    resolved = _text_field(_value_field(response, "_hidden_params"), "custom_llm_provider")
    if resolved:
        return resolved
    configured = _text_field(getattr(instance, "kwargs", None), "custom_llm_provider")
    if configured:
        return configured
    model = _text_field(instance, "model")
    if model and "/" in model:
        return model.split("/", 1)[0]
    return None


def _openrouter_cost(instance: Any, response: Any, usage: Any) -> str | None:
    """The USD amount OpenRouter reported as the call's cost, as a decimal string.

    OpenRouter states a call's cost in credits, which are USD, as ``usage.cost``.
    DSPy 3.5 keeps the provider's body in the response's ``provider_data``;
    DSPy 3.3 and 3.4 keep LiteLLM's usage, which carries the key through. The amount is
    the float's shortest round-trip digits written without an exponent, which
    reproduces the wire's digits. Anything other than a finite non-negative
    number within serve's bounds records nothing.
    """
    if _resolved_provider(instance, response) != "openrouter":
        return None
    for container in (
        _value_field(_value_field(response, "provider_data"), "usage"),
        _value_field(response, "usage"),
        usage,
    ):
        cost = _value_field(container, "cost")
        if cost is None:
            continue
        if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
            return None
        amount = format(Decimal(repr(cost)), "f")
        return amount if _PROVIDER_COST.fullmatch(amount) else None
    return None


def _lm15_cache_hit(entry: Any, response: Any) -> bool | None:
    """Recognize a DSPy cache hit on a DSPy >= 3.4 lm15-native call.

    Nothing on the history entry or the ``Response`` says the cache answered.
    DSPy's ``CallResult.load`` rebuilds the cached ``Response`` with its token
    counts intact and gives the call an empty ``usage``, and the history entry
    copies that empty ``usage``. A fresh native call derives the entry's
    ``usage`` from those same counts, so it is empty only when the
    ``Response`` has none. An empty entry ``usage`` beside a ``Response`` that
    does carry counts is therefore a cache hit.

    Returns ``None`` when the shapes do not establish one either way.
    """
    if not isinstance(entry, dict) or entry.get("usage") != {}:
        return None
    usage = getattr(response, "usage", None)
    if usage is None or isinstance(usage, Mapping):
        return None
    counts = (getattr(usage, name, None) for name in ("input_tokens", "output_tokens", "total_tokens"))
    return True if any(isinstance(count, int) for count in counts) else None


def _selected_family(instance: Any) -> str | None:
    """The API family DSPy runs a ``model_type="auto"`` LM on.

    DSPy's own backend selection resolves it for an LM on a named engine, offline. An LM
    on a custom engine runs on the family its engine states it speaks (``model_type``).
    Usage is shaped like Chat Completions on every route, so it cannot tell the families
    apart.
    """
    engine = getattr(instance, "engine", None)
    if not isinstance(engine, str):
        return _text_field(engine, "model_type")
    try:
        from dspy.clients.backend_selection import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
            select_backend,
        )

        return select_backend(instance).model_type
    except Exception:
        return None


def _usage_dialect(instance: Any, usage: Any) -> str | None:
    """Name the response surface only when its shape establishes one."""
    # A decision client (DSPy's `TypeSafe`) speaks System One. Its usage names chat's token
    # fields, so the shape alone would misname it. DSPy dispatches on the same flag.
    if getattr(instance, "supports_decision_requests", False) is True:
        return "system_one"
    model_type = _text_field(instance, "model_type")
    if model_type == "auto":
        model_type = _selected_family(instance)
    if model_type == "responses":
        return "responses"
    if model_type in {"chat", "text"}:
        return "chat_completions"
    if _usage_field(usage, "inputTokens") is not None or _usage_field(usage, "outputTokens") is not None:
        return "converse"
    if _usage_field(usage, "prompt_tokens") is not None or _usage_field(usage, "completion_tokens") is not None:
        return "chat_completions"
    return None


def _cache_ttl_requested(*values: Any) -> str | None:
    """Return one unambiguous requested cache TTL from request data."""
    found: set[str] = set()

    def visit(value: Any, in_cache_control: bool = False) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"cache_ttl", "cache_ttl_requested"} and child is not None:
                    found.add(str(child))
                elif in_cache_control and key == "ttl" and child is not None:
                    found.add(str(child))
                else:
                    visit(child, in_cache_control or key == "cache_control")
        elif isinstance(value, (list, tuple)):
            for child in value:
                visit(child, in_cache_control)

    for value in values:
        visit(value)
    return next(iter(found)) if len(found) == 1 else None


def _request_selector(entry: Any, instance: Any, key: str) -> str | None:
    history_kwargs = _value_field(entry, "kwargs")
    return _text_field(history_kwargs, key) or _text_field(getattr(instance, "kwargs", None), key)


def _response_text(response: Any, key: str) -> str | None:
    """Read provider response metadata from DSPy's supported containers."""
    for container in (
        response,
        _value_field(response, "provider_data"),
        _value_field(response, "metadata"),
        _value_field(response, "_hidden_params"),
    ):
        found = _text_field(container, key)
        if found:
            return found
    return None


#: lm15 finish reasons whose chat spelling differs. lm15 names a tool-call stop
#: in the singular (``FinishReason`` in DSPy's vendored ``lm15/types.py``); its
#: ``stop``, ``length`` and ``content_filter`` are already the chat words.
_LM15_FINISH_REASONS = {"tool_call": "tool_calls"}


def _finish_reason(response: Any) -> str | None:
    """Read why the model stopped, from whichever response shape answered.

    Chat puts it on a choice. DSPy's typed ``LMResponse`` (3.3) puts it on an
    output. The lm15 ``Response`` a DSPy >= 3.4 engine returns carries it at the
    top level. The Responses API has none of these: it reports a ``status``
    plus, when the answer was cut short, an ``incomplete_details.reason``. All of
    them map onto the chat vocabulary, which is what serve's truncation warning
    reads — a Responses ``max_output_tokens`` and a chat ``length`` are the same
    fact and must land on the same word.

    Returns ``None`` when the response reports nothing about it.
    """
    if response is None:
        return None

    choices = getattr(response, "choices", None)
    if choices:
        reason = getattr(choices[0], "finish_reason", None)
        if reason:
            return str(reason)

    outputs = getattr(response, "outputs", None)
    if isinstance(outputs, list) and outputs:
        reason = getattr(outputs[0], "finish_reason", None)
        if reason:
            return str(reason)

    reason = getattr(response, "finish_reason", None)
    if isinstance(reason, str) and reason:
        return _LM15_FINISH_REASONS.get(reason, reason)

    incomplete = getattr(response, "incomplete_details", None)
    reason = incomplete.get("reason") if isinstance(incomplete, dict) else getattr(incomplete, "reason", None)
    if reason:
        return "length" if reason == "max_output_tokens" else str(reason)

    status = getattr(response, "status", None)
    if not isinstance(status, str) or not status:
        return None
    if status != "completed":
        # "failed", "in_progress" — recorded as reported rather than guessed at.
        return status
    items = getattr(response, "output", None) or []
    for item in items:
        kind = item.get("type") if isinstance(item, dict) else getattr(item, "type", None)
        if kind == "function_call":
            return "tool_calls"
    return "stop"


# The `optimization.role` an LM call in each GEPA phase is priced under. A metric scores a
# rollout, so its calls are rollout spend; reflection proposes the next candidate.
_OPTIMIZATION_PHASE_ROLES = {"metric": "rollout", "reflection": "reflection"}


def _run_labels(producer_context: Mapping[str, Any]) -> dict[str, Any]:
    """The labels a run gives its traces, from the context its runtime bound.

    The run's metadata and tags reach the trace's own maps, which every label map
    folds in below its labels, so only the run's ``labels`` are read here. They are
    user labels, so a key in a reserved namespace is left out, the rule
    ``execute(labels=)`` applies. A value that is not a string or a list of strings
    is left out too, and the label caps apply when the trace seals.
    """
    out: dict[str, Any] = {}
    entries = producer_context.get("labels")
    if isinstance(entries, Mapping):
        for key, value in entries.items():
            if not isinstance(key, str) or trace_labels.is_reserved(key):
                continue
            try:
                out[key] = trace_labels.normalize_value(key, value)
            except ValueError:
                continue
    return out


class _CallbackBase:
    """Shared state and span-tracking primitives for the CmpndCallback mixins."""

    # Default max size per field (64KB)
    DEFAULT_MAX_FIELD_SIZE = 65536

    def __init__(
        self,
        capture_inputs: bool | None = None,
        capture_outputs: bool | None = None,
        capture_prompts: bool | None = None,
        max_input_field_size: int | None = None,
        max_output_field_size: int | None = None,
        stream_trace_starts: bool | None = None,
        own_config: configuration.Config | None = None,
        optimization_phase: str | None = None,
        producer_context: dict[str, Any] | None = None,
        stream_owned_traces: bool = False,
        root_trace_id: UUID | str | None = None,
    ) -> None:
        # A runtime that runs a program for someone else (a worker's kernel) streams
        # every trace this callback owns: each span is exported as it ends and the
        # trace ends with a finalize, so a call that stops early keeps what it
        # already did. The default streams only an RLM root, because outside such a
        # runtime each streamed span is its own request.
        self._stream_owned_traces = stream_owned_traces
        # The ID the first root trace takes, so the runtime knows the run's root trace
        # before the program runs. Later root traces mint their own. Refused at
        # construction when malformed, rather than at the first root call.
        if root_trace_id is not None and not isinstance(root_trace_id, UUID):
            try:
                root_trace_id = UUID(str(root_trace_id))
            except ValueError:
                raise ValueError(f"root_trace_id must be a UUID, got {root_trace_id!r}") from None
        self._pending_root_trace_id: UUID | None = root_trace_id
        # Per process, so a forked child never waits on a lock its parent held at the fork.
        self._root_trace_id_lock = process_local.Lock()
        # A client passes its own config here; the auto_instrument callback leaves
        # it None and reads the process-global config live, so a reconfigure()
        # after this callback is built still changes what the global path emits.
        # A client's config, by contrast, is fixed at construction: the tags,
        # credentials and endpoint it stamps and publishes through never follow a
        # later cmpnd.configure(). That fixedness is what keeps a client
        # orthogonal to the global config.
        self._own_config = own_config
        producer_context = producer_context or {}
        self._producer_references = tuple(
            (name, producer_context[name])
            for name in (
                "program_id",
                "deployment_id",
                "deployment_run_id",
                "optimization_run_id",
                "eval_run_id",
                "compiled_from_run_id",
            )
            if producer_context.get(name) is not None
        )
        self._producer_tags = tuple((producer_context.get("tags") or {}).items())
        self._producer_metadata = tuple((producer_context.get("metadata") or {}).items())
        self._producer_projects = (
            tuple(producer_context["project_tags"]) if "project_tags" in producer_context else None
        )
        self._producer_labels = _run_labels(producer_context)
        # The optimization phase this callback traces for a run it does not own: an
        # executor that scores a hosted rollout with the author's metric ("metric") or runs
        # the author's GEPA proposer ("reflection"). Such a process knows the program the
        # run optimizes and not the run's id, which the ingest key it pushes with decides.
        # With a phase set, an LM call outside any trace becomes a standalone GEPA trace as
        # a local optimization's judge and reflection calls do, and a trace a module opens
        # is tagged with the phase. None is every other caller.
        if optimization_phase not in (None, *_OPTIMIZATION_PHASE_ROLES):
            raise ValueError(
                f"optimization_phase must be one of {sorted(_OPTIMIZATION_PHASE_ROLES)} or None, "
                f"got {optimization_phase!r}"
            )
        self._optimization_phase = optimization_phase
        # Set once this callback has warned that a declared name replaced the program
        # id its config read from the environment, so the warning appears once per client.
        self._warned_name_over_id = False

        # Resolve feature flags: explicit param > config > default
        config = own_config or configuration.get_config()
        self._capture_inputs = (
            capture_inputs if capture_inputs is not None else (config.capture_inputs if config else True)
        )
        # Emit an in_progress start for every root trace, not just RLM. Streaming
        # owned traces always sends starts, whatever the program configured: a
        # receiver of streamed spans drops the spans and the finalize of a trace it
        # never saw start, so a streamed trace without its start is lost whole.
        self._stream_trace_starts = stream_owned_traces or (
            stream_trace_starts if stream_trace_starts is not None else (config.stream_trace_starts if config else True)
        )
        self._capture_outputs = (
            capture_outputs if capture_outputs is not None else (config.capture_outputs if config else True)
        )
        self._capture_prompts = (
            capture_prompts if capture_prompts is not None else (config.capture_prompts if config else True)
        )

        # Resolve field size limits: explicit param > config > default
        if max_input_field_size is not None:
            self._max_input_field_size = max_input_field_size
        elif config and config.max_input_size:
            self._max_input_field_size = config.max_input_size
        else:
            self._max_input_field_size = self.DEFAULT_MAX_FIELD_SIZE

        if max_output_field_size is not None:
            self._max_output_field_size = max_output_field_size
        elif config and config.max_output_size:
            self._max_output_field_size = config.max_output_size
        else:
            self._max_output_field_size = self.DEFAULT_MAX_FIELD_SIZE

        # Maps DSPy call_id -> the span it opened
        self._call_id_to_span: dict[str, OpenSpan] = {}

        # Maps DSPy call_id -> module instance (for extracting info at end)
        self._call_id_to_instance: dict[str, Any] = {}

        # Maps an LM call's call_id -> the newest entry in its LM's history when
        # the call started, or None for an empty history. See _HistoryClaims.
        self._call_id_to_history_tail: dict[str, Any] = {}
        # The history entries ended LM calls have read, so no entry is read twice.
        self._history_claims = _HistoryClaims()

        # Track trace roots
        self._root_call_ids: set[str] = set()

        # GEPA's bootstrap tracer temporarily patches the evaluated program's
        # forward method to return (prediction, bootstrap trace). Track that
        # wrapper itself so ordinary tuples at roots or under Evaluate stay intact.
        self._gepa_bootstrap_call_ids: set[str] = set()

        # The closed spans of each open trace, by trace_id: a batched trace's body, and
        # every trace's token and cost totals.
        self._trace_spans: dict[str, list[ClosedSpan]] = {}

        # Active eval run - stored on instance to work across threads
        # (contextvars are thread-local, but DSPy Evaluate runs in parallel threads)
        self._active_eval_run = None

        # Eval handler (owns eval-specific state)
        self._eval_handler = eval_handler.EvalHandler(self)

        # Active optimization run ID - stored on instance for same thread-safety reason.
        # Prefixed text id (`op_…`), minted via cmpnd.identity.
        self._active_optimization_run_id: str | None = dict(self._producer_references).get("optimization_run_id")

        # Token usage from LM calls without a trace context (e.g., GEPA reflection calls)
        # Accumulated during optimization and included in the finalization payload
        # Structure: {model_name: {"prompt_tokens": int, "completion_tokens": int}}
        self._orphaned_lm_usage: dict[str, dict[str, int]] = {}

        # Last eval's trace IDs - stored for optimization tracker to pick up
        self._last_eval_trace_ids: list[UUID] = []
        # Eval trace batches not yet claimed by a GEPA event. Full-validation
        # evaluations can run several candidates concurrently, so one mutable
        # "last" batch cannot preserve every candidate's evidence. The GEPA
        # callback matches these batches to the trace IDs stamped on each
        # candidate's outputs, then removes only the batch it claimed.
        self._unclaimed_eval_trace_ids: list[list[UUID]] = []

        # RLM parent spans: trace_id_str -> the open RLM span
        self._rlm_parent_spans: dict[str, OpenSpan] = {}

        # Track which traces use streaming export (thread-safe lookup for child spans)
        self._streaming_traces: dict[str, bool] = {}

        # In-flight interpreter tool-call frames, keyed by DSPy call_id (unique per
        # call, so this map is thread-safe the way _call_id_to_span is). An
        # interpreter tool call fires on_interpreter_tool_call_*, and a real
        # dspy.Tool fires an on_tool_* pair nested inside it; the frame lets the
        # tool_call end suppress its own synthesized span when a real tool span
        # already covered the call. Which frame a nested on_tool_start marks is
        # carried by the _current_interpreter_tool_frame contextvar, not by this
        # map, so overlapping runs on different threads stay isolated. See
        # _InterpreterMixin.
        self._interpreter_tool_frames: dict[str, dict[str, Any]] = {}

        # call_id -> start time for interpreter startup/shutdown, whose duration
        # folds into an attribute on the enclosing span rather than its own span.
        self._interpreter_lifecycle_starts: dict[str, datetime] = {}

        # Adapter span -> the adapter instance that opened it, and the call_ids
        # whose adapter span was collapsed into an enclosing one. DSPy wraps
        # ``format`` and ``parse`` once per subclass level, so one adapter call
        # fires the hooks once per level; see _AdapterMixin._start_adapter_span.
        self._adapter_span_owner: dict[UUID, int] = {}
        self._collapsed_adapter_calls: set[str] = set()
        # Open adapter spans that render an RLM turn's prompt, whose inputs drop
        # repl_history (see _AdapterMixin._thin_rlm_adapter_inputs).
        self._rlm_turn_adapter_spans: set[UUID] = set()

        # Parent span -> the last adapter ``format`` span under it and the full
        # value of each prompt key it stored whole, for the LM calls that follow
        # to reference. See _AdapterMixin._remember_rendered_prompt and
        # _LMMixin._reference_rendered_prompt.
        self._rendered_prompts: dict[UUID, tuple[OpenSpan, dict[str, Any]]] = {}

        # Open module span -> id() of its module instance, so an adapter span can
        # name the predictor it renders for. And (trace, predictor) -> the last
        # rendering of each prompt text the client can rebuild in full, by its
        # path in the format span's outputs, as (the format span storing it, its
        # full text). Dropped when the trace ends. See
        # _AdapterMixin._extend_previous_rendering.
        self._module_instance_by_span: dict[UUID, int] = {}
        self._last_rendering: dict[tuple[str, int], dict[tuple[str | int, ...], tuple[UUID, str]]] = {}

        self._last_messages: dict[tuple[str, int], tuple[UUID, list[Any]]] = {}

        # Only a finished format span can supply the next adapter turn's prefix.
        self._history_base: dict[UUID, tuple[UUID, list[Any]]] = {}
        self._pending_history: dict[UUID, list[Any]] = {}

        # Ensure exporter is running
        self._ensure_exporter()

    def _clear_optimization_trace_state(self) -> None:
        """Release trace batches and ownership held by a finished optimization."""
        self._active_optimization_run_id = None
        self._last_eval_trace_ids.clear()
        self._unclaimed_eval_trace_ids.clear()

    @property
    def traces_globally(self) -> bool:
        """Whether this is the ``auto_instrument()`` callback, which reads the global config.

        A client's callback has its own config. The global callback records sketch
        mode, which declares no program names.
        """
        return self._own_config is None

    def _resolve_project_tags(self) -> list[str] | None:
        """The project tags this callback stamps on the builders it creates.

        A client callback stamps its own fixed tags. The auto_instrument callback
        reads the live global config, so a reconfigure() after it was built still
        changes the tags it emits — the behavior the builders' factory default
        already gives, kept here so both paths resolve tags one way.
        """
        if self._own_config is not None:
            return self._own_config.project_tags
        return configuration._current_project_tags()

    def _resolve_labels(self) -> dict[str, Any]:
        """The configured labels this callback stamps, resolved as project tags are."""
        if self._own_config is not None:
            return dict(self._own_config.labels)
        return configuration._current_labels()

    def _resolve_program_id(self) -> str | None:
        """The program id this callback stamps on the traces it creates.

        Resolved the way project tags are: a client callback's own config, else
        the live global config.
        """
        if self._own_config is not None:
            return self._own_config.program_id
        return configuration._current_program_id()

    def _stamp(self, draft: TraceDraft) -> None:
        """Stamp this callback's trace context on ``draft`` before any spans begin.

        A trace from a call that declares a program name carries the name and no id,
        and the exporter resolves the name. The declared name wins over a program id the
        client's config read from ``CMPND_PROGRAM_ID``, and the callback warns once that it did.
        A trace that gets neither gets a generated name in `_create_trace`.
        """
        draft.project_tags = list(self._resolve_project_tags() or ())
        draft.labels = self._resolve_labels()
        producer_program_id = dict(self._producer_references).get("program_id")
        program_id = producer_program_id or self._resolve_program_id()
        name = None if producer_program_id else _declared_program_name()
        if name is not None:
            if program_id is not None and not self._warned_name_over_id:
                self._warned_name_over_id = True
                logger.warning(
                    "cmpnd: traces of program %r go to the program with that name, and program id %s is not used.",
                    name,
                    program_id,
                )
            draft.declared_name = name
            program_id = None
        draft.program_id = program_id

    def _current_exporter(self) -> TraceSink | None:
        """The exporter this callback publishes through.

        A client publishes through the pool keyed by its own credentials; the
        auto_instrument callback publishes through the process-global exporter.
        Both honor a worker's injected in-memory collector. A client creates its
        pooled transport on demand here, not only at construction: whether it owns
        one depends on the config state (a worker injection vs a cmpnd config),
        and that state can change between constructing the client and its first
        publish — so the publish path resolves and creates, never just reads.
        """
        if self._own_config is not None:
            from . import _exporter_pool

            return _exporter_pool.ensure_exporter_started(self._own_config)
        return exporter.get_exporter()

    def _apply_producer_context(self, trace: TraceDraft) -> None:
        for name, value in self._producer_references:
            setattr(trace, name, value)
        if dict(self._producer_references).get("program_id") is not None:
            trace.declared_name = trace.generated_name = None
        if self._producer_projects is not None:
            trace.project_tags = list(self._producer_projects)
        # A run's tags and metadata are more specific than the process defaults
        # already on the trace, so they override them.
        trace.tags.update(self._producer_tags)
        trace.metadata.update(self._producer_metadata)
        trace.labels.update(self._producer_labels)

    def _ensure_exporter(self) -> TraceSink | None:
        """Start this callback's exporter if it is not already running."""
        if self._own_config is not None:
            from . import _exporter_pool

            return _exporter_pool.ensure_exporter_started(self._own_config)
        return exporter.ensure_exporter_started()

    def _new_span(
        self, name: str, span_type: models.SpanType, *, root: bool = False, adapter_type: str | None = None
    ) -> OpenSpan:
        """``context.create_child_span`` stamped with this callback's field limits.

        The capture path truncates each field to the limits; stamping them on the
        span makes its close bound the whole body by the same limits rather than by
        the 64 KiB default. A span outside any trace takes this callback's context: its
        program and runs.
        """
        span_context: SpanContext | None = None
        export_context: ExportContext | None = None
        if context.get_current_trace() is None:
            span_context, export_context = self._untraced_span_context()
        return context.create_child_span(
            name,
            span_type,
            root=root,
            span_context=span_context,
            export_context=export_context,
            adapter_type=adapter_type,
            max_input_size=self._max_input_field_size,
            max_output_size=self._max_output_field_size,
        )

    def _untraced_trace_labels(self) -> tuple[tuple[str, ...], dict[str, str], str | None]:
        """The projects, tags and optimization phase of a trace that opens at a span
        outside any trace."""
        config = self._own_config or configuration.get_config()
        projects = tuple(
            self._producer_projects if self._producer_projects is not None else self._resolve_project_tags() or ()
        )
        # Most specific wins: process defaults, then the run's tags.
        tags = {**(config.default_tags if config else {}), **dict(self._producer_tags)}
        run_id = self._active_optimization_run_id or context.get_current_optimization_run_id()
        phase = self._optimization_phase or (("metric" if self._active_eval_run else "reflection") if run_id else None)
        if phase is not None:
            tags["optimization_phase"] = phase
        return projects, tags, phase

    def _untraced_span_context(self) -> tuple[SpanContext, ExportContext]:
        """The context of a span that opens outside any trace, and its program decision."""
        references = dict(self._producer_references)
        run_id = self._active_optimization_run_id or context.get_current_optimization_run_id()
        optimization_run_id = references.get("optimization_run_id") or run_id
        eval_run_id = references.get("eval_run_id") or (
            self._active_eval_run.eval_run_id if self._active_eval_run else None
        )
        stated_program_id = references.get("program_id")
        program_id = stated_program_id or self._resolve_program_id() or context.optimization_program_id(run_id)
        declared = None if stated_program_id else _declared_program_name()
        if declared is not None:
            program_id = None
        span_context = SpanContext(
            program_id=program_id,
            deployment_id=references.get("deployment_id"),
            deployment_run_id=references.get("deployment_run_id"),
            optimization_run_id=optimization_run_id,
            eval_run_id=eval_run_id,
            compiled_from_run_id=references.get("compiled_from_run_id"),
        )
        export_context = ExportContext(
            ProgramName(declared) if declared else None,
            program_id,
            declared is None or program_id is not None,
        )
        return span_context, export_context

    def _forget_trace_references(self, trace_id: UUID) -> None:
        """Drop the per-trace state reference encoding keeps, once the trace ends."""
        self._history_base.pop(trace_id, None)
        for parent, (fmt_span, _) in list(self._rendered_prompts.items()):
            if fmt_span.trace_id == trace_id:
                self._rendered_prompts.pop(parent, None)
        for key in [k for k in self._last_rendering if k[0] == str(trace_id)]:
            self._last_rendering.pop(key, None)
            self._last_messages.pop(key, None)

    def _track_span(self, span: ClosedSpan) -> None:
        """Register a closed span under its trace, for its body and its totals."""
        self._trace_spans.setdefault(str(span.trace_id), []).append(span)

    def _report_span(self, span: ClosedSpan) -> None:
        """Track a closed span, and send it now when its trace streams."""
        self._track_span(span)
        if self._should_stream_span(span):
            exp = self._current_exporter()
            if exp:
                exp.export_span(span)

    def _should_stream_span(self, span: ClosedSpan) -> bool:
        """Whether this span is exported on its own rather than with its trace's batch.

        True for a span in a streaming trace (an RLM root, or every trace of a
        callback that streams the traces it owns). False for a span in a batched
        trace, which its trace's finalize sends. Every span the callback records
        belongs to a trace it started, because a hook with no trace in its context
        either opens one (a module call, an LM call) or records nothing, so a span
        is never streamed into a trace whose start the SDK never sent.
        """
        trace = context.get_current_trace()
        if trace is not None:
            return trace.streaming
        return self._streaming_traces.get(str(span.trace_id), False)


class _ModuleMixin(_CallbackBase):
    """DSPy module callbacks (forward start/end) and module/signature helpers."""

    def on_module_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle DSPy module forward() start."""
        dspy, _ = _get_dspy()

        # Determine span type based on module class
        span_type = self._get_span_type_for_module(instance, dspy)

        # A module call with no trace in its context roots one. That covers a call
        # beneath a span in no trace, such as the Evaluate span, which holds many
        # independent program runs and parents none of them. An open trace still
        # wins: a user's span around an Evaluate owns it.
        parent_span = context.get_current_span()
        if helpers.is_gepa_bootstrap_wrapper(instance):
            self._gepa_bootstrap_call_ids.add(call_id)
        is_root = parent_span is None or context.get_current_trace() is None

        if is_root:
            # Start a new trace
            self._root_call_ids.add(call_id)
            draft = self._create_trace(instance)

            # Carry the root module's type so serve can classify the trace at
            # start — before any span lands — instead of inferring it
            # from span shape later.
            draft.root_span_type = span_type.value
            # RLM traces use streaming export (per-span); everything else
            # batches its spans and sends the whole trace at finalize, unless the
            # callback streams every trace it owns.
            draft.streaming = span_type == models.SpanType.RLM or self._stream_owned_traces
            trace = draft.start()
            context.set_current_trace(trace)
            self._streaming_traces[str(trace.trace_id)] = trace.streaming

            # Emit an in_progress start row for EVERY root trace, not
            # just streaming/RLM ones, so a non-RLM program is visible the moment
            # it starts (`traces list --status in_progress`, a lookupable id)
            # instead of only appearing at finalize. `trace.streaming` still
            # governs per-span vs batch export below — only the start emission is
            # generalized. The start and full body identify the same logical
            # trace, with independent completion and annotation reports. The
            # exporter coalesces them when the full body preserves every fact.
            if self._stream_trace_starts:
                exp = self._current_exporter()
                if exp:
                    exp.export_trace_start(trace.start_record())

        # Create the span
        span = self._new_span(
            f"{instance.__class__.__name__}.forward",
            span_type,
            root=is_root,
        )

        # Capture DSPy-specific attributes
        self._capture_module_attributes(span, instance)

        # Capture inputs
        if self._capture_inputs:
            # Optimization examples return Predict inputs without their trace.
            # Keep the history inline so each example stands on its own.
            cleaned_inputs = helpers.clean_inputs(inputs, dspy, self._max_input_field_size)
            span.set_inputs(cleaned_inputs)

        # Store mappings
        self._call_id_to_span[call_id] = span
        self._call_id_to_instance[call_id] = instance
        self._module_instance_by_span[span.span_id] = id(instance)

        # Track RLM parent spans for repl_history population
        if span_type == models.SpanType.RLM and span.trace_id:
            self._rlm_parent_spans[str(span.trace_id)] = span

        # RLM repl_history: when PREDICT N+1 starts, its trajectory input (see
        # RLM_TRAJECTORY_INPUTS) contains the output from step N's code execution.
        if (
            span_type == models.SpanType.PREDICT
            and span.trace_id
            and parent_span
            and getattr(parent_span, "span_type", None) == models.SpanType.RLM
        ):
            rlm_parent = self._rlm_parent_spans.get(str(span.trace_id))
            if rlm_parent and rlm_parent.repl_history:
                # inputs may be {"kwargs": {"repl_history": ...}} or {"repl_history": ...}
                kwargs = inputs.get("kwargs") or {}
                trajectory = next(
                    (
                        value
                        for name in RLM_TRAJECTORY_INPUTS
                        for value in (inputs.get(name), kwargs.get(name))
                        if value is not None
                    ),
                    None,
                )
                last_output = _last_rlm_turn_output(trajectory)
                if last_output is not None:
                    rlm_parent.repl_history[-1]["output"] = last_output
                    # Surface the previous turn's code output on THIS (turn N+1)
                    # span so a streaming reader can fill in turn N's notebook
                    # output mid-run, rather than waiting for the whole trajectory
                    # on the RLM parent span at finalize. The prior
                    # turn's span has already ended + been exported, so it rides
                    # here instead; the RLM's final turn (no successor) still
                    # resolves at finalize. Capped like an output field so a large
                    # stdout can't bloat the streamed span.
                    prev = last_output if isinstance(last_output, str) else str(last_output)
                    cap = self._max_output_field_size
                    if len(prev) > cap:
                        prev = prev[:cap] + f"\n\n… (truncated, {len(prev)} chars total)"
                    span.attributes["rlm.prev_output"] = prev

        # Push to context stack
        context.push_span(span)

    def on_module_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        """Handle DSPy module forward() completion."""
        dspy, _ = _get_dspy()

        span = self._call_id_to_span.pop(call_id, None)
        instance = self._call_id_to_instance.pop(call_id, None)
        is_gepa_capture_boundary = call_id in self._gepa_bootstrap_call_ids
        self._gepa_bootstrap_call_ids.discard(call_id)

        if not span:
            logger.warning(f"No span found for call_id: {call_id}")
            return

        in_optimization = (
            self._active_optimization_run_id is not None or context.get_current_optimization_run_id() is not None
        )
        captured_outputs = (
            helpers.normalize_gepa_bootstrap_output(outputs, dspy, in_optimization=in_optimization)
            if is_gepa_capture_boundary
            else outputs
        )

        ended_at = datetime.now(timezone.utc)

        if not exception:
            # Capture outputs
            if self._capture_outputs and captured_outputs is not None:
                cleaned_outputs = helpers.clean_outputs(captured_outputs, instance, dspy, self._max_output_field_size)
                span.set_outputs(cleaned_outputs)

        # A module span records no token usage. Its LM call spans carry each
        # call's usage, and a trace's totals sum every span, so usage copied
        # from the Prediction here would count each call once more per
        # enclosing module.

        # Pop from context stack
        context.pop_span()

        # An adapter rendering this module's prompt is only ever referenced by an
        # LM call under this module, which has ended with it.
        self._rendered_prompts.pop(span.span_id, None)
        self._module_instance_by_span.pop(span.span_id, None)

        # RLM repl_history: append trajectory data from PREDICT children
        if span.trace_id:
            trace_id_str = str(span.trace_id)
            rlm_parent = self._rlm_parent_spans.get(trace_id_str)
            is_rlm_predict = bool(
                rlm_parent and span.span_type == models.SpanType.PREDICT and span.parent_span_id == rlm_parent.span_id
            )
            if is_rlm_predict and rlm_parent:
                # RLM PREDICT outputs have "reasoning" and "code" fields
                out = span.outputs or {}
                if "reasoning" in out or "code" in out:
                    rlm_parent.repl_history.append(
                        {
                            "turn": len(rlm_parent.repl_history),
                            "reasoning": out.get("reasoning", ""),
                            "code": out.get("code", ""),
                        }
                    )

                # Thin RLM PREDICT inputs: strip the growing
                # trajectory to avoid O(N²) data.  The trajectory is
                # captured on the parent RLM span's repl_history instead.
                # Note: these are regular predict turns, NOT subcalls.
                # Subcalls are LM_CALL spans fired by code execution.
                for name in RLM_TRAJECTORY_INPUTS:
                    if span.inputs and name in span.inputs:
                        span.inputs.pop(name, None)
                        span.attributes["thinned"] = "true"
                    if span.inputs and "kwargs" in span.inputs:
                        kw = span.inputs.get("kwargs")
                        if isinstance(kw, dict) and name in kw:
                            kw.pop(name, None)
                            span.attributes["thinned"] = "true"

            # When the RLM span ends, extract the last step's output from the
            # final trajectory (no subsequent PREDICT to carry it).
            # Skip "FINAL: ..." outputs — these contain the entire RLM result
            # dict and are not meaningful code cell outputs.
            if span.span_type == models.SpanType.RLM:
                if rlm_parent and rlm_parent.repl_history and captured_outputs is not None:
                    try:
                        last_output = None
                        traj = captured_outputs.trajectory if hasattr(captured_outputs, "trajectory") else None
                        if traj and hasattr(traj, "entries") and traj.entries:
                            last_output = traj.entries[-1].output
                        elif isinstance(traj, list) and traj:
                            last_entry = traj[-1]
                            if isinstance(last_entry, dict) and "output" in last_entry:
                                last_output = last_entry["output"]
                        # Don't store FINAL outputs — they duplicate the full
                        # RLM result and would crash the notebook view.
                        if last_output and not str(last_output).startswith("FINAL:"):
                            rlm_parent.repl_history[-1]["output"] = last_output
                    except (AttributeError, IndexError, TypeError):
                        pass
                self._rlm_parent_spans.pop(trace_id_str, None)

        # Close the span, which a streaming trace sends now.
        self._report_span(span.close(at=ended_at, error=exception))

        # If this was a root call, end the trace
        if call_id in self._root_call_ids:
            self._root_call_ids.discard(call_id)
            started = context.get_current_trace()
            if started:
                trace_id_str = str(started.trace_id)
                trace = started.end(self._trace_spans.pop(trace_id_str, []), at=ended_at, error=exception)
                logger.debug("Trace %.8s ended with %d spans", trace_id_str, len(trace.spans))

                self._eval_handler.collect_trace(trace)

                # A streaming trace ends with a finalize; a batched one goes whole.
                exp = self._current_exporter()
                if exp:
                    submit(trace, exp)

                # Correlate the returned Prediction to its trace.
                # Stored under a leading underscore so it stays a plain instance
                # attribute — a bare name would route into dspy.Prediction's field
                # store and surface as a phantom output field. Read it back via the
                # public `cmpnd.trace_id(pred)` accessor. Best-effort: a non-Prediction
                # or immutable return must never break the call.
                if captured_outputs is not None:
                    try:
                        captured_outputs._cmpnd_trace_id = trace_id_str
                    except (AttributeError, TypeError):
                        pass

                # Clean up streaming traces tracking
                self._streaming_traces.pop(trace_id_str, None)
                self._forget_trace_references(trace.trace_id)

                context.set_current_trace(None)

    # ==================== Helper Methods ====================

    def _get_span_type_for_module(self, instance: Any, dspy: Any) -> models.SpanType:
        """Map DSPy module instance to span type."""
        if isinstance(instance, dspy.Retrieve):
            return models.SpanType.RETRIEVE
        elif isinstance(instance, dspy.RLM):
            return models.SpanType.RLM
        elif isinstance(instance, dspy.ReAct):
            return models.SpanType.REACT
        elif isinstance(instance, dspy.ChainOfThought):
            return models.SpanType.CHAIN_OF_THOUGHT
        elif isinstance(instance, dspy.Predict):
            return models.SpanType.PREDICT
        elif isinstance(instance, dspy.Adapter):
            return models.SpanType.ADAPTER_FORMAT  # Will be refined
        else:
            return models.SpanType.MODULE

    def _capture_module_attributes(self, span: OpenSpan, instance: Any) -> None:
        """Capture DSPy-specific module attributes."""
        span.module_type = instance.__class__.__name__
        span.module_name = getattr(instance, "name", None) or instance.__class__.__name__

        # Capture signature info for Predict-based modules
        signature = None
        if hasattr(instance, "signature"):
            signature = instance.signature
        elif hasattr(instance, "predict") and hasattr(instance.predict, "signature"):
            signature = instance.predict.signature

        if signature:
            # Get signature name, avoiding generic "StringSignature" from DSPy optimizers
            sig_name = getattr(signature, "__name__", None)
            if not sig_name or sig_name == "StringSignature":
                # Fall back to field-based name: "input1, input2 -> output1, output2"
                sig_name = identity.build_signature_summary(signature)
            span.signature_name = sig_name or str(signature)
            span.signature_instructions = getattr(signature, "instructions", None)

            # Each field's type as DSPy spells it and the JSON Schema pydantic generates
            # for it. A schema carries the definitions it references, so each one reads
            # on its own.
            described = field_types.describe_signature(signature)

            # Extract input field info (names, types, descriptions, schemas)
            if hasattr(signature, "input_fields"):
                input_fields = signature.input_fields
                span.signature_input_fields = list(input_fields.keys())
                span.signature_input_field_types = [field.annotation for field in described.inputs]
                # A field records only the description the program states, so DSPy's
                # `${name}` placeholder for a field declared without one reads as "".
                span.signature_input_field_descs = [
                    field_types.stated_description(name, field_info) or "" for name, field_info in input_fields.items()
                ]
                span.signature_input_field_schemas = described.self_contained_inputs()

            # Extract output field info (names, types, descriptions, schemas)
            if hasattr(signature, "output_fields"):
                output_fields = signature.output_fields
                span.signature_output_fields = list(output_fields.keys())
                span.signature_output_field_types = [field.annotation for field in described.outputs]
                span.signature_output_field_descs = [
                    field_types.stated_description(name, field_info) or "" for name, field_info in output_fields.items()
                ]
                span.signature_output_field_schemas = described.self_contained_outputs()

            # For ChainOfThought, also capture extended signature
            if hasattr(instance, "extended_signature"):
                ext_sig = instance.extended_signature
                span.attributes["extended_signature"] = getattr(ext_sig, "signature", str(ext_sig))

        # Capture demo count and contents if available
        demos = getattr(instance, "demos", None)
        if demos:
            span.demo_count = len(demos)
            span.demos = [models._safe_serialize(d) for d in demos]

    def _next_root_trace_id(self) -> UUID:
        """The supplied root trace ID the first time, then a fresh one per root trace."""
        with self._root_trace_id_lock:
            supplied, self._pending_root_trace_id = self._pending_root_trace_id, None
        return supplied or uuid4()

    def _create_trace(self, instance: Any) -> TraceDraft:
        """Draft the trace a root module call starts."""
        config = self._own_config or configuration.get_config()

        trace = TraceDraft(trace_id=self._next_root_trace_id(), module_class=instance.__class__.__name__)
        self._stamp(trace)

        # Attach the run ids this trace starts under, from this callback's own
        # state right now — not at finalize (on_module_end), where the
        # optimization or eval may already have ended for a trace that
        # outlives it. These are the same sources finalization read before
        # this change; reading them here only moves *when* they're read, not
        # what they read.
        #
        # Optimization reads the callback field first, then the shared
        # contextvar. GEPA's start hook and both SDK compile wrappers
        # both publish the reserved id on the installed callback before
        # evaluator workers start. The contextvar supports a call with no
        # active optimization field on this callback.
        #
        # Eval has no such gap — on_evaluate_start always sets the instance
        # field in the same call that sets the contextvar — so it stays
        # instance-field only, deliberately without the same fallback: adding
        # one would read a DIFFERENT callback's eval off the same process-wide
        # contextvar for a nested scoped client with no eval of its own.
        #
        # Both are callback-wide fields, not thread- or call-scoped: a
        # concurrent unrelated call on another thread sharing this callback,
        # or a nested scoped client's call inside another client's
        # optimization metric, can still adopt a run it did not start via the
        # contextvar fallback. Pre-existing behavior, unchanged by this
        # attach-at-start change.
        if self._active_optimization_run_id:
            trace.optimization_run_id = self._active_optimization_run_id
        else:
            ctx_opt_run_id = context.get_current_optimization_run_id()
            if ctx_opt_run_id:
                trace.optimization_run_id = ctx_opt_run_id

        if self._active_eval_run:
            trace.eval_run_id = self._active_eval_run.eval_run_id

        # Capture signature info for the root module - this identifies the program
        signature = None
        if hasattr(instance, "signature"):
            signature = instance.signature
        elif hasattr(instance, "predict") and hasattr(instance.predict, "signature"):
            signature = instance.predict.signature

        if signature:
            # Single-signature module (Predict, ChainOfThought, etc.)
            sig_name = getattr(signature, "__name__", None)
            if not sig_name or sig_name == "StringSignature":
                sig_name = identity.build_signature_summary(signature)
            trace.signature_name = sig_name or str(signature)

            described = field_types.describe_signature(signature)
            if hasattr(signature, "input_fields"):
                trace.signature_input_fields = list(signature.input_fields.keys())
                trace.signature_input_field_types = [field.annotation for field in described.inputs]

            if hasattr(signature, "output_fields"):
                trace.signature_output_fields = list(signature.output_fields.keys())
                trace.signature_output_field_types = [field.annotation for field in described.outputs]

            trace.signature_summary = identity.build_signature_summary(signature)
        else:
            # Multi-child module: collect Predict children via DSPy's own walker
            # for metadata.
            dspy_mod, _ = _get_dspy()
            children: list[tuple[str, Any]] = []
            if dspy_mod and hasattr(instance, "named_predictors"):
                for attr_name, pred in instance.named_predictors():
                    sig = getattr(pred, "signature", None)
                    if sig is not None:
                        children.append((attr_name, sig))

            if children:
                trace.signature_name = instance.__class__.__name__

                # Build component_signatures for grouped field display
                components: list[JsonObject] = []
                for attr_name, sig in children:
                    described = field_types.describe_signature(sig)
                    inputs: list[JsonObject] = []
                    outputs: list[JsonObject] = []
                    if hasattr(sig, "input_fields"):
                        for fname, ftype in zip(sig.input_fields, described.inputs):
                            inputs.append({"field": fname, "type": ftype.annotation})
                    if hasattr(sig, "output_fields"):
                        for fname, ftype in zip(sig.output_fields, described.outputs):
                            outputs.append({"field": fname, "type": ftype.annotation})
                    components.append({"name": attr_name, "inputs": list(inputs), "outputs": list(outputs)})
                trace.component_signatures = components

        described = context.describe_trace(trace.optimization_run_id, str(trace.trace_id))
        # The run's own word on one of its traces wins over the program the run optimizes.
        if described.program_name is not None:
            trace.program_id, trace.declared_name = None, described.program_name
        # A trace that declares neither an id nor a name takes the program of the
        # optimization run it belongs to, so a run's judge modules land in the program it
        # optimizes. Otherwise a root module call is where a program runs, so it is where
        # an unnamed one gets its generated name. A span never names a program.
        if trace.program_id is None and trace.declared_name is None:
            trace.program_id = context.optimization_program_id(trace.optimization_run_id)
        if trace.program_id is None and trace.declared_name is None:
            trace.generated_name = program_naming.generated_program_name(instance)
            _warn_once_about_generated_name(trace)

        # Detect if this is a compiled program (from optimization)
        if hasattr(instance, "_optimization_run_id"):
            trace.compiled_from_run_id = str(instance._optimization_run_id)
        # A program loaded from an optimization's downloaded result names the
        # version it is, the d_ id serve put in the state's carrier. A deployment
        # the trace already runs under names it instead.
        version = getattr(instance, "_cmpnd_deployment_id", None)
        if version is not None and trace.deployment_id is None:
            trace.deployment_id = str(version)

        # Process default tags first, then the run's own labels over them.
        if config and config.default_tags:
            trace.tags.update(config.default_tags)
        self._apply_producer_context(trace)
        # A trace opened while this callback traces a phase, or while a local run
        # calls its metric, is the metric's or the proposer's, never a rollout, even
        # when its module is the program's own class.
        phase = self._optimization_phase or context.get_current_optimization_phase() or described.phase
        # Any other trace a run of this process owns runs the program it optimizes.
        if phase is None and trace.optimization_run_id is not None:
            phase = "rollout"
        trace.optimization_phase = phase
        trace.labels.update(described.labels)
        trace.labels.update(context.get_current_trace_labels())
        return trace


class _LMMixin(_CallbackBase):
    """DSPy LM callbacks (on_lm_start/on_lm_end)."""

    def on_lm_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle LM __call__ start."""
        dspy, _ = _get_dspy()

        parent_span = context.get_current_span()
        # An LM call with no trace in its context roots a trace of its own, so its
        # tokens and cost are recorded. It takes no parent: a span on the stack
        # outside any trace, such as the Evaluate span around a judge metric, is
        # in no trace the call could join.
        standalone = context.get_current_trace() is None
        if standalone:
            parent_span = None

        span = self._new_span(
            f"{instance.__class__.__name__}.__call__",
            models.SpanType.LM_CALL,
            root=standalone,
        )

        # Capture LM-specific attributes
        span.model_name = getattr(instance, "model", None)
        span.model_provider = helpers.infer_provider(instance)

        if self._optimization_phase is not None:
            span.attributes["optimization.role"] = _OPTIMIZATION_PHASE_ROLES[self._optimization_phase]
        elif self._active_optimization_run_id is not None or context.get_current_optimization_run_id() is not None:
            span.attributes["optimization.role"] = "rollout"

        # The usage fields read one named value each out of the raw kwargs. The
        # span attributes copy only what helpers.SAFE_LM_KWARGS names, because
        # the kwargs also hold provider credentials.
        lm_kwargs = getattr(instance, "kwargs", None) or {}
        span.lm_usage = models.LMUsageObservationV1(
            sdk_call_id=call_id,
            model_requested=span.model_name,
            service_tier_requested=_text_field(lm_kwargs, "service_tier"),
            cache_ttl_requested=_cache_ttl_requested(lm_kwargs, inputs),
            binding=_text_field(instance, "binding"),
        )
        span.attributes.update(
            {
                "lm.model_type": getattr(instance, "model_type", "unknown"),
                "lm.cache": str(getattr(instance, "cache", False)),
                **{f"lm.{k}": str(v) for k, v in helpers.safe_lm_kwargs(lm_kwargs).items()},
            }
        )

        # Detect RLM subcall: parent span is an RLM span
        if parent_span and getattr(parent_span, "span_type", None) == models.SpanType.RLM:
            span.attributes["rlm.subcall"] = "true"

        # Capture prompt/messages if enabled. A credential passed to the call itself, as in
        # `lm(prompt, api_key=...)`, is stripped first: every member of the org reads a span.
        # The rendered prompt becomes a reference before truncation, so the rest of the
        # inputs keep the whole budget.
        if self._capture_prompts:
            referenced = self._reference_rendered_prompt(parent_span, helpers.without_credentials(inputs))
            span.set_inputs(helpers.clean_inputs(referenced, dspy, self._max_input_field_size))

        if standalone:
            self._open_standalone_lm_trace(call_id, instance, span)

        self._call_id_to_span[call_id] = span
        # Store LM instance reference to access history for token usage
        self._call_id_to_instance[call_id] = instance
        self._call_id_to_history_tail[call_id] = _history_tail(instance)
        context.push_span(span)

    def _reference_rendered_prompt(self, parent_span: OpenSpan | None, inputs: dict[str, Any]) -> dict[str, Any]:
        """``inputs`` with the rendered prompt as references to the adapter output it came from.

        The adapter's ``format`` span ended just before this call started, under
        the same parent, and stored the rendered prompt (``references.prompt_keys``).
        In the list shape, ``messages`` equal to the stored ``result`` becomes a
        ``_same_as`` reference to it. In the typed shape, each of ``prompt.system``
        and ``prompt.messages`` equal to the stored key becomes a reference to that
        key, and the rest of the request stays inline. Values are compared in full,
        before any truncation. Clients expand references on request.
        Anything else, such as messages the adapter changed after rendering or an
        LM call no adapter rendered for, like an RLM ``llm_query``, keeps a full
        copy, so a mismatch costs bytes, never correctness. Each LM call the
        adapter makes from one rendering gets the references.
        """
        remembered = self._rendered_prompts.get(parent_span.span_id) if parent_span is not None else None
        if remembered is None:
            return inputs
        fmt_span, rendered = remembered
        fmt_id = str(fmt_span.span_id)
        if "result" in rendered:
            if "messages" in inputs and references.same_json(
                models._safe_serialize(inputs["messages"]), rendered["result"]
            ):
                return {**inputs, "messages": references.same_as(fmt_id, "outputs", ["result"])}
            return inputs
        if inputs.get("prompt") is None:
            return inputs
        prompt = models._safe_serialize(inputs["prompt"])
        if not isinstance(prompt, dict):
            return inputs
        referenced = dict(prompt)
        for key in references.TYPED_PROMPT_KEYS:
            if key in rendered and key in prompt and references.same_json(prompt[key], rendered[key]):
                referenced[key] = references.same_as(fmt_id, "outputs", [key])
        return inputs if referenced == prompt else {**inputs, "prompt": referenced}

    def on_lm_end(
        self,
        call_id: str,
        outputs: dict[str, Any] | None,
        exception: Exception | None = None,
    ) -> None:
        """Handle LM __call__ completion."""
        span = self._call_id_to_span.pop(call_id, None)
        instance = self._call_id_to_instance.pop(call_id, None)
        tail_at_start = self._call_id_to_history_tail.pop(call_id, None)
        if not span:
            return

        ended_at = datetime.now(timezone.utc)

        # A call that raised recorded no entry, and the newest one belongs to another call.
        latest_entry: Any = (
            None if exception is not None else self._history_claims.claim(instance, tail_at_start, outputs)
        )
        response: Any = None
        usage: Any = None
        usage_reported = False
        if latest_entry is not None:
            try:
                usage_reported, usage = _history_usage(latest_entry)
                response = _value_field(latest_entry, "response")
                logger.debug(
                    f"LM history usage for {span.model_name}: usage_type={type(usage).__name__}, usage={usage}"
                )
            except (IndexError, AttributeError, TypeError) as e:
                logger.debug(f"LM history access failed: {e}")
        else:
            logger.debug(f"No history entry for {span.model_name} (call_id={call_id})")

        if not usage_reported and isinstance(outputs, dict) and "usage" in outputs:
            usage = outputs.get("usage")
            usage_reported = usage is not None
            if response is None:
                response = outputs

        observation = span.lm_usage
        if observation is not None:
            observation.observed_at = ended_at
            observation.outcome = "success" if exception is None else None
            cache_hit = _bool_field(response, "cache_hit")
            if cache_hit is None:
                cache_hit = _bool_field(_value_field(response, "_hidden_params"), "cache_hit")
            if cache_hit is None:
                cache_hit = _lm15_cache_hit(latest_entry, response)
            observation.dspy_client_cache_hit = cache_hit
            observation.usage_reported = usage_reported and cache_hit is not True
            # A cache hit spent nothing: the cost belongs to the call that filled the cache.
            provider_cost = _openrouter_cost(instance, response, usage) if cache_hit is not True else None
            observation.provider_cost = provider_cost
            # OpenRouter's credits are USD, and its response names no currency.
            observation.provider_cost_currency = "USD" if provider_cost is not None else None
            serialized_usage = models._safe_serialize(usage)
            observation.usage_raw = (
                serialized_usage if observation.usage_reported and isinstance(serialized_usage, dict) else None
            )
            observation.usage_dialect = _usage_dialect(instance, usage)
            if observation.usage_dialect in {"chat_completions", "responses"}:
                observation.prompt_inclusion = "includes_cache_reads"
            elif observation.usage_dialect in {"converse", "system_one"}:
                # System One serves nothing from a cache, so its prompt is all fresh input.
                observation.prompt_inclusion = "excludes_cache_reads"

            if usage_reported and usage is not None:
                evidence = _normalize_usage_evidence(usage)
                for name, value in evidence.items():
                    setattr(observation, name, value)
                # A chat or responses prompt count holds cache writes as well as cache
                # reads: OpenAI reports both in prompt_tokens_details, and LiteLLM adds
                # Anthropic's cache_creation_input_tokens to prompt_tokens.
                cache_writes = observation.cache_write_tokens or 0
                if (
                    observation.prompt_tokens is not None
                    and observation.cache_read_tokens is not None
                    and observation.prompt_inclusion == "includes_cache_reads"
                    and observation.cache_read_tokens + cache_writes <= observation.prompt_tokens
                ):
                    observation.fresh_input_tokens = (
                        observation.prompt_tokens - observation.cache_read_tokens - cache_writes
                    )
                elif observation.prompt_tokens is not None and observation.prompt_inclusion == "excludes_cache_reads":
                    observation.fresh_input_tokens = observation.prompt_tokens

            requested_model = _text_field(latest_entry, "model")
            if requested_model:
                observation.model_requested = requested_model
            reported_model = _text_field(latest_entry, "response_model") or _text_field(response, "model")
            if reported_model:
                observation.model_reported = reported_model
            requested_tier = _request_selector(latest_entry, instance, "service_tier")
            if requested_tier:
                observation.service_tier_requested = requested_tier
            requested_ttl = _cache_ttl_requested(_value_field(latest_entry, "kwargs"))
            if requested_ttl:
                observation.cache_ttl_requested = requested_ttl
            effective_tier = _response_text(response, "service_tier")
            if effective_tier:
                observation.service_tier_effective = effective_tier
            observation.provider_response_id = _response_text(response, "response_id") or _response_text(response, "id")
            observation.egress_call_id = _response_text(response, "egress_call_id") or _text_field(
                latest_entry, "egress_call_id"
            )

        if not exception:
            if usage:
                counts = _normalize_usage(usage)
                span.prompt_tokens = counts["prompt_tokens"] or 0
                span.completion_tokens = counts["completion_tokens"] or 0
                span.total_tokens = counts["total_tokens"] or 0
                span.cached_prompt_tokens = counts["cached_prompt_tokens"] or 0
                span.reasoning_tokens = counts["reasoning_tokens"]
                span.cache_write_tokens = counts["cache_write_tokens"]
                logger.debug(f"LM usage captured: {span.total_tokens} tokens")
            else:
                logger.debug(f"NO usage data for {span.model_name} (call_id={call_id})")

            # Extract finish_reason from LM history response
            finish_reason = _finish_reason(response)
            if finish_reason:
                span.set_attribute("lm.finish_reason", finish_reason)

            # Capture response outputs (truncated)
            if outputs and self._capture_outputs:
                span.set_outputs(
                    helpers.truncate_outputs(helpers.without_request_echo(outputs), self._max_output_field_size)
                )

        context.pop_span()
        closed = span.close(at=ended_at, error=exception)

        # The LM call that opened its own trace ends it, sending the trace whole.
        if call_id in self._root_call_ids:
            self._root_call_ids.discard(call_id)
            self._finish_standalone_lm_trace(closed)
            return

        # LM spans carry the trace's token counts.
        self._report_span(closed)

    def _open_standalone_lm_trace(self, call_id: str, instance: Any, span: OpenSpan) -> None:
        """Open a trace rooted at ``span``, an LM call with no trace in its context.

        A call made outside any program lands here: a bare ``lm(...)``, a metric
        that calls an LM directly as an LLM judge does, or the GEPA optimizer's
        own calls. The trace carries what ``_new_span`` stamped on the span for a
        call outside any trace, the configured program id or declared name and the
        eval and optimization runs, and this callback's project tags, tags and
        labels, so the call's tokens and cost are recorded and attributed. Spans the call itself
        opens, such as a wrapper LM's inner call, join the trace. It is sent whole
        when the call ends, as a batched trace is.

        A call during an optimization is GEPA machinery, outside any rollout, and
        its trace is named "GEPA". Two phases produce such calls. "reflection" is
        GEPA's instruction proposer, run between evaluations. "metric" is an LLM
        judge that calls the LM directly, run during evaluation after the
        program's trace has closed; ``_new_span`` tells them apart by whether an
        eval run is active. A metric that grades through a dspy module instead
        opens an ordinary trace at that module. A run's describer can say that a call
        is a "rollout", and its trace is then named for the LM's class. A callback built with an
        ``optimization_phase`` takes its phase from that, and may have no run id:
        it traces the metric or the proposer of a run whose id the ingest key the
        trace is pushed with decides. Serve accounts for these calls' cost from
        the span, so they never reach ``_orphaned_lm_usage``.
        """
        span_context = span.context
        projects, tags, phase = self._untraced_trace_labels()
        described = context.describe_trace(span_context.optimization_run_id, str(span.trace_id))
        if described.phase is not None and self._optimization_phase is None:
            phase = described.phase
            tags["optimization_phase"] = phase
        # The span opened just now and no record holds its context yet, so its program can still change.
        if described.program_name is not None and dict(self._producer_references).get("program_id") is None:
            span_context = span.context = dataclasses.replace(span_context, program_id=None)
            span.export_context = ExportContext(ProgramName(described.program_name))
        # A described rollout is the program's own call, which ``on_lm_start`` gave its role.
        optimizers_own = phase in _OPTIMIZATION_PHASE_ROLES
        if optimizers_own:
            span.attributes["gepa.phase"] = phase
            span.attributes["optimization.role"] = _OPTIMIZATION_PHASE_ROLES[phase]

        draft = TraceDraft(
            trace_id=span.trace_id,
            module_class="GEPA" if optimizers_own else instance.__class__.__name__,
            signature_name=span.model_name or phase,
            program_id=span_context.program_id,
            deployment_id=span_context.deployment_id,
            deployment_run_id=span_context.deployment_run_id,
            compiled_from_run_id=span_context.compiled_from_run_id,
            optimization_run_id=span_context.optimization_run_id,
            eval_run_id=span_context.eval_run_id,
            root_span_type=span.span_type.value,
            project_tags=list(projects),
            tags=tags,
            metadata=dict(self._producer_metadata),
            labels={
                **self._resolve_labels(),
                **self._producer_labels,
                **described.labels,
                **context.get_current_trace_labels(),
            },
            optimization_phase=phase,
            # The call's span already holds the trace's program decision.
            export_context=span.export_context,
        )

        self._root_call_ids.add(call_id)
        self._streaming_traces[str(draft.trace_id)] = False
        context.set_current_trace(draft.start(at=span.start_time))

    def _finish_standalone_lm_trace(self, span: ClosedSpan) -> None:
        """End the trace ``_open_standalone_lm_trace`` opened for ``span`` and send it whole."""
        started = context.get_current_trace()
        context.set_current_trace(None)
        if started is None:
            return
        trace_id_str = str(started.trace_id)
        spans = [span, *self._trace_spans.pop(trace_id_str, [])]
        self._streaming_traces.pop(trace_id_str, None)
        self._forget_trace_references(started.trace_id)

        error = (span.error_message or "") if span.outcome == "error" else None
        trace = started.end(spans, at=span.end_time, error=error)
        exp = self._current_exporter()
        if exp:
            exp.export_trace(trace)


class _AdapterMixin(_CallbackBase):
    """DSPy adapter callbacks (format/parse start/end)."""

    def on_adapter_format_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle adapter format() start."""
        self._start_adapter_span(call_id, instance, inputs, "format", models.SpanType.ADAPTER_FORMAT)

    def on_adapter_format_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        """Handle adapter format() completion."""
        self._end_adapter_span(call_id, outputs, exception)

    def on_adapter_parse_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle adapter parse() start."""
        self._start_adapter_span(call_id, instance, inputs, "parse", models.SpanType.ADAPTER_PARSE)

    def on_adapter_parse_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        """Handle adapter parse() completion."""
        self._end_adapter_span(call_id, outputs, exception)

    def _start_adapter_span(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
        method: str,
        span_type: models.SpanType,
    ) -> None:
        dspy, _ = _get_dspy()

        # Collapse a re-entrant call. ``Adapter.__init_subclass__`` wraps
        # ``format`` and ``parse`` with ``with_callbacks`` on every subclass, so
        # ``JSONAdapter.format`` fires these hooks twice and ``BAMLAdapter.format``
        # three times, each with a fresh call_id and the same instance. The
        # wrappers call each other directly, so no other span can sit between
        # them: when the current span is this method's adapter span on this very
        # instance, this call is an inner level of it. The outermost span is kept,
        # which is the one whose output reaches the LM. A user adapter that
        # overrides the method and calls ``super()`` collapses the same way; its
        # inner output may differ, and the outer span still records what the LM
        # received.
        current = context.get_current_span()
        if (
            current is not None
            and current.span_type == span_type
            and self._adapter_span_owner.get(current.span_id) == id(instance)
        ):
            self._collapsed_adapter_calls.add(call_id)
            # An outer wrapper wraps another wrapper, whose signature is
            # ``(instance, *args, **kwargs)``, so DSPy reports its inputs as a
            # bare positional list. The innermost level wraps the real method and
            # names them (signature, demos, inputs), so the kept span takes those.
            if self._capture_inputs and _positional_only(current.inputs) and not _positional_only(inputs):
                if current.span_id in self._rlm_turn_adapter_spans:
                    inputs = self._thin_rlm_adapter_inputs(current, inputs)
                current.set_inputs(
                    helpers.clean_inputs(
                        self._adapter_history_inputs(current, inputs), dspy, self._max_input_field_size
                    )
                )
            return

        # An adapter called with no trace in its context, as by code that formats a
        # prompt outside any program, has no trace to record into.
        if context.get_current_trace() is None:
            context.warn_untraced_once("dspy adapter call")
            return

        # Extract adapter type from instance class name
        adapter_type = instance.__class__.__name__  # e.g., "ChatAdapter", "JSONAdapter"

        span = self._new_span(
            f"{instance.__class__.__name__}.{method}",
            span_type,
            adapter_type=adapter_type,
        )

        if self._is_rlm_turn(current):
            self._rlm_turn_adapter_spans.add(span.span_id)
        if self._capture_inputs:
            if span.span_id in self._rlm_turn_adapter_spans:
                inputs = self._thin_rlm_adapter_inputs(span, inputs)
            span.set_inputs(
                helpers.clean_inputs(self._adapter_history_inputs(span, inputs), dspy, self._max_input_field_size)
            )

        self._call_id_to_span[call_id] = span
        self._adapter_span_owner[span.span_id] = id(instance)
        context.push_span(span)

    def _adapter_history_inputs(self, span: OpenSpan, inputs: dict[str, Any]) -> dict[str, Any]:
        """Snapshot a growing History before truncation and before the next tool runs."""
        if span.span_type != models.SpanType.ADAPTER_FORMAT:
            return inputs
        path = ("inputs", "history")
        if references.value_at(inputs, ("kwargs", *path)) is not None:
            path = ("kwargs", *path)
        history = references.value_at(inputs, path)
        if history is None or not isinstance(history, getattr(_dspy, "History", ())):
            return inputs
        snapshot = models._safe_serialize(history)
        messages = references.value_at(snapshot, ("messages",))
        if not isinstance(messages, list) or not messages:
            return inputs
        self._pending_history[span.span_id] = messages
        prior = self._history_base.get(span.trace_id)
        if prior:
            fmt_id, base = prior
            ref = references.ref(str(fmt_id), "inputs", ["inputs", "history", "messages"])
            extension = references.extend_messages(base, messages, ref)
            if extension is not None:
                snapshot = {**snapshot, "messages": extension}
        return references.with_value_at(inputs, path, snapshot)

    def _is_rlm_turn(self, span: OpenSpan | None) -> bool:
        """Whether ``span`` is a ``Predict`` directly under the trace's RLM span."""
        if span is None or span.span_type != models.SpanType.PREDICT or not span.trace_id:
            return False
        rlm_parent = self._rlm_parent_spans.get(str(span.trace_id))
        return rlm_parent is not None and span.parent_span_id == rlm_parent.span_id

    @staticmethod
    def _thin_rlm_adapter_inputs(span: OpenSpan, inputs: dict[str, Any]) -> dict[str, Any]:
        """Drop the growing trajectory from an RLM turn's adapter inputs.

        The adapter's ``inputs`` argument is the turn's ``Predict`` inputs, which
        ``on_module_end`` already thins for the same reason: the RLM span carries
        the trajectory once, as its ``repl_history`` attribute. The rendered
        messages in the adapter's output still hold the history the LM saw. The
        ``thinned`` attribute is the notebook's RLM-turn signal, as on the
        ``Predict`` span.
        """
        predict_inputs = inputs.get("inputs")
        if not isinstance(predict_inputs, dict) or not any(name in predict_inputs for name in RLM_TRAJECTORY_INPUTS):
            return inputs
        span.attributes["thinned"] = "true"
        return {**inputs, "inputs": {k: v for k, v in predict_inputs.items() if k not in RLM_TRAJECTORY_INPUTS}}

    def _end_adapter_span(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        if call_id in self._collapsed_adapter_calls:
            # An inner wrapper level of a call the enclosing span records.
            self._collapsed_adapter_calls.discard(call_id)
            return
        span = self._call_id_to_span.pop(call_id, None)
        if not span:
            return
        self._adapter_span_owner.pop(span.span_id, None)
        self._rlm_turn_adapter_spans.discard(span.span_id)

        ended_at = datetime.now(timezone.utc)

        if not exception:
            if self._capture_outputs and outputs:
                rendered = models._safe_serialize(outputs)
                if span.span_type == models.SpanType.ADAPTER_FORMAT:
                    # The outputs as stored: a typed Prompt as its own dict, a list
                    # of messages under "result". Encode against the previous
                    # rendering first, then truncate: only a suffix that alone
                    # overflows the budget is cut.
                    body = rendered if isinstance(rendered, dict) else {"result": rendered}
                    encoded = self._extend_previous_rendering(span, body)
                    stored = encoded if isinstance(rendered, dict) else encoded["result"]
                    span.set_outputs(helpers.truncate_outputs(stored, self._max_output_field_size))
                    self._record_rendering(span, body)
                    self._remember_rendered_prompt(span, body)
                else:
                    span.set_outputs(helpers.truncate_outputs(rendered, self._max_output_field_size))

        context.pop_span()

        # Adapter spans carry the adapter type the trace reports.
        closed = span.close(at=ended_at, error=exception)
        self._report_span(closed)
        history = self._pending_history.pop(span.span_id, None)
        if history is not None:
            stored = references.value_at(closed.content.detail.inputs, ("inputs", "history", "messages"))
            if stored is not None and references.resolves_in_full(stored):
                self._history_base[span.trace_id] = (span.span_id, history)

    def _rendering_key(self, span: OpenSpan) -> tuple[str, int] | None:
        """The (trace, predictor instance) a ``format`` span renders for, if any."""
        if span.parent_span_id is None:
            return None
        predictor = self._module_instance_by_span.get(span.parent_span_id)
        return None if predictor is None else (str(span.trace_id), predictor)

    def _extend_previous_rendering(self, span: OpenSpan, body: dict[str, Any]) -> dict[str, Any]:
        """``body`` with each prompt text that extends the predictor's last one encoded.

        A predictor called once per turn — an RLM's action step, a ReAct step —
        renders the previous turn's prompt plus what the turn added. For each text
        of the prompt (``references.prompt_text_leaves``) that begins with the text
        at the same path in the last rendering this predictor stored in this trace,
        the text becomes an ``_extends`` envelope over that stored text. In the
        typed shape this covers the system prompt, which is the same on every turn,
        as well as each message's text parts. Matching compares the full rendered
        text and needs no knowledge of the module. The base may itself be an
        extension. The client resolves the chain.
        """
        key = self._rendering_key(span)
        previous = self._last_rendering.get(key) if key else None
        if previous is None:
            return body
        encoded = body
        prior = self._last_messages.get(key) if key else None
        if prior and isinstance(body.get("messages"), list):
            fmt_id, messages = prior
            extension = references.extend_messages(
                messages, body["messages"], references.ref(str(fmt_id), "outputs", ["messages"])
            )
            if extension is not None:
                encoded = {**body, "messages": extension}
        for path, text in references.prompt_text_leaves(body):
            stored_path = references.stored_prompt_path(encoded, path)
            base = previous.get(path)
            if stored_path is None or base is None:
                continue
            base_span_id, base_text = base
            env = references.extends(base_text, text, references.ref(str(base_span_id), "outputs", list(path)))
            if env is not None:
                encoded = references.with_value_at(encoded, stored_path, env)
        return encoded

    def _record_rendering(self, span: OpenSpan, body: dict[str, Any]) -> None:
        """Keep this rendering as the base for the predictor's next one.

        A text becomes the next base only where its stored form resolves to the
        full text: a whole string, or an extension whose suffix survived
        truncation. Where it was cut, the previous base at that path stays, so the
        next turn extends a text serve can still rebuild.
        """
        key = self._rendering_key(span)
        if key is None or not references.prompt_keys(body):
            return
        messages = body.get("messages")
        stored = references.value_at(span.outputs, ("messages",))
        if isinstance(messages, list) and stored is not None and references.resolves_in_full(stored):
            self._last_messages[key] = (span.span_id, messages)
        previous = self._last_rendering.get(key) or {}
        current: dict[tuple[str | int, ...], tuple[UUID, str]] = {}
        for path, text in references.prompt_text_leaves(body):
            stored_path = references.stored_prompt_path(span.outputs, path)
            kept = references.value_at(span.outputs, stored_path) if stored_path else None
            resolvable = kept == text or (
                isinstance(kept, dict)
                and set(kept) == {"_extends", "_prefix_chars", "_suffix"}
                and isinstance(kept["_suffix"], str)
            )
            if resolvable:
                current[path] = (span.span_id, text)
            elif path in previous:
                current[path] = previous[path]
        self._last_rendering[key] = current

    def _remember_rendered_prompt(self, span: OpenSpan, body: dict[str, Any]) -> None:
        """Keep a ``format`` span's full rendered prompt for the LM calls that follow.

        The adapter hands exactly this prompt to the LM, which starts after this
        span ended, as its sibling under the same parent.
        ``_reference_rendered_prompt`` compares the LM's prompt with it and writes
        references where they are equal. A prompt key is kept only when its stored
        value resolves in full: a list truncated into an envelope cannot be walked
        into, and the LM span then keeps its own copy of that key.
        """
        if span.parent_span_id is None:
            return
        kept = {}
        for key in references.prompt_keys(body):
            stored = references.value_at(span.outputs, (key,))
            if stored is not None and references.resolves_in_full(stored):
                kept[key] = body[key]
        if kept:
            self._rendered_prompts[span.parent_span_id] = (span, kept)
        else:
            self._rendered_prompts.pop(span.parent_span_id, None)


class _ToolMixin(_CallbackBase):
    """DSPy tool callbacks (on_tool_start/on_tool_end)."""

    def on_tool_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle tool execution start."""
        dspy, _ = _get_dspy()

        # Skip ReAct's own final-output tool
        tool_name = getattr(instance, "name", "unknown")
        if _runtime_tools.is_react_final_tool(tool_name, instance):
            return

        # A tool call with no trace in its context records nothing. The usual cause
        # is a harness that runs tools on threads that do not carry the caller's
        # context, and a one-span trace for each call would bury the program's own
        # traces.
        if context.get_current_trace() is None:
            context.warn_untraced_once("dspy tool call")
            return

        # A real dspy.Tool span is firing beneath an interpreter tool call, so the
        # tool_call end must not synthesize its own row for the same call. Mark the
        # frame active in THIS execution context (the contextvar), not a global
        # stack top, so a concurrent run on another thread is unaffected.
        active_frame = _current_interpreter_tool_frame.get()
        if active_frame is not None:
            active_frame["had_real_tool"] = True

        span = self._new_span(f"Tool.{tool_name}", models.SpanType.TOOL)

        # Tool-specific attributes
        span.attributes.update(
            {
                "tool.name": tool_name,
                "tool.description": getattr(instance, "desc", ""),
            }
        )

        if self._capture_inputs:
            cleaned_inputs = helpers.clean_inputs(inputs, dspy, self._max_input_field_size)
            # Tools only use kwargs
            cleaned_inputs.pop("args", None)
            span.set_inputs(cleaned_inputs)

        self._call_id_to_span[call_id] = span
        context.push_span(span)

    def on_tool_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        """Handle tool execution completion."""
        span = self._call_id_to_span.pop(call_id, None)
        if not span:
            return

        ended_at = datetime.now(timezone.utc)

        if not exception and self._capture_outputs and outputs:
            span.set_outputs(helpers.truncate_outputs(outputs, self._max_output_field_size))

        context.pop_span()

        # RLM repl_history: add observation from TOOL to the latest turn
        rlm_parent = self._rlm_parent_spans.get(str(span.trace_id))
        if rlm_parent and rlm_parent.repl_history:
            observation = str(outputs) if outputs is not None else ""
            rlm_parent.repl_history[-1]["observation"] = observation

        self._report_span(span.close(at=ended_at, error=exception))


# The input an RLM action turn receives its growing trajectory in: `repl_history` (a
# `REPLHistory`) on DSPy 3.4 and earlier, and `history` (a `dspy.History` whose messages
# each carry a `repl_entry`) from DSPy 3.5, whose extract turn still takes
# `repl_history`. RLM reserves both names, so neither is ever a program's own input.
RLM_TRAJECTORY_INPUTS = ("repl_history", "history")


def _last_rlm_turn_output(trajectory: Any) -> Any:
    """The previous turn's code output from an RLM turn's trajectory input, or None."""
    entries = getattr(trajectory, "entries", None)
    if entries:
        return getattr(entries[-1], "output", None)
    messages = getattr(trajectory, "messages", None)
    if messages and isinstance(messages[-1], dict):
        return getattr(messages[-1].get("repl_entry"), "output", None)
    return None


# The variables DSPy hands the interpreter when RLM or Flex installs its sandboxed `dspy`:
# `__dspy_host_token` on DSPy 3.4.x (`dspy.primitives.facade.HOST_TOKEN_VAR`), and
# `__dspy_spec` from DSPy 3.5 (the argument `dspy.primitives.facade.BOOTSTRAP` reads).
# That setup runs as the session's first cell on every forward, and it is DSPy's
# machinery rather than a step the program took, so it records no span. Spelled out
# rather than imported because older DSPy has no such module.
SANDBOX_SETUP_VARIABLES = frozenset({"__dspy_host_token", "__dspy_spec"})

# The line DSPy 3.5's RLM adds to each cell the model wrote, before the cell runs in a
# sandbox (`dspy.predict.rlm._REBIND`). It is DSPy's machinery, so a cell's span records
# the code without it. It follows any `from __future__` imports, so it is removed where
# it stands.
RLM_CELL_PRELUDE = (
    'if "__dspy_guest_spec" in globals(): __import__("sys").modules["dspy.primitives.sandbox_guest"].bind(globals())\n'
)


class _InterpreterMixin(_CallbackBase):
    """DSPy CodeInterpreter callbacks — one span per REPL code execution.

    DSPy >=3.3.1 decorates ``PythonInterpreter.execute`` with ``@with_callbacks``,
    so a module that runs code in the interpreter — ``RLM``, ``ProgramOfThought``,
    ``CodeAct``, ``Flex``, every module reaching it through ``_create_interpreter``
    — dispatches ``on_interpreter_execute_start`` / ``on_interpreter_execute_end``
    around each cell. One ``interpreter_execute`` span records the cell: the code
    in, its captured stdout out, wall time, and the error type when the cell
    raised. The ``SUBMIT()`` result comes back wrapped in ``FinalOutput``, recorded
    distinctly from stdout so a reader can tell the run's answer from a cell's
    print output.
    """

    def on_interpreter_execute_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle a CodeInterpreter code execution start — one REPL cell."""
        # An interpreter event with no trace in its context, such as a pooled
        # pre-warm or a caller-owned interpreter used outside a program call, has no
        # trace to record into, so it records nothing.
        if context.get_current_trace() is None:
            return
        variables = inputs.get("variables")
        if isinstance(variables, dict) and not SANDBOX_SETUP_VARIABLES.isdisjoint(variables):
            return

        span = self._new_span(f"{instance.__class__.__name__}.execute", models.SpanType.INTERPRETER_EXECUTE)

        if self._capture_inputs:
            code = inputs.get("code")
            if isinstance(code, str):
                code = code.replace(RLM_CELL_PRELUDE, "", 1)
            if code is not None:
                span.set_inputs({"code": helpers.truncate_field(code, self._max_input_field_size, depth=1)})

        self._call_id_to_span[call_id] = span
        context.push_span(span)

    def on_interpreter_execute_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: BaseException | None = None,
    ) -> None:
        """Handle a CodeInterpreter code execution end."""
        span = self._call_id_to_span.pop(call_id, None)
        if not span:
            return

        ended_at = datetime.now(timezone.utc)

        if not exception:
            if self._capture_outputs and outputs is not None:
                # execute() returns FinalOutput(...) for a SUBMIT() cell and the
                # captured stdout string for an ordinary cell. Record the two
                # distinctly: FinalOutput carries the run's answer, stdout the
                # cell's print output.
                if type(outputs).__name__ == "FinalOutput":
                    final = getattr(outputs, "output", outputs)
                    span.set_outputs({"final_output": helpers.truncate_outputs(final, self._max_output_field_size)})
                    span.attributes["interpreter.submitted"] = "true"
                else:
                    span.set_outputs({"stdout": helpers.truncate_outputs(outputs, self._max_output_field_size)})

        context.pop_span()
        self._report_span(span.close(at=ended_at, error=exception))

    def on_interpreter_tool_call_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle a tool call made from interpreter code (invoke_tool).

        A frame is opened but no span is created yet: a real dspy.Tool nested in
        this call emits its own TOOL span (nested under the enclosing execute
        span, the current top of the stack), and the end handler synthesizes a
        TOOL span only when no real tool span covered the call — the case of a
        builtin like llm_query, which fires no tool hook.
        """
        del instance  # DSPy keyword-calls this hook; the interpreter instance is unused
        trace = context.get_current_trace()
        if trace is None:
            return
        frame: dict[str, Any] = {
            "tool_name": inputs.get("tool_name", "unknown"),
            "inputs": inputs.get("kwargs", {}),
            "had_real_tool": False,
            "parent_span": context.get_current_span(),
            "start_time": datetime.now(timezone.utc),
        }
        frame["trace"] = trace
        self._interpreter_tool_frames[call_id] = frame
        # Publish this frame as the one a nested on_tool_start marks, in this
        # context only. The token restores the prior frame (nested tool calls) on
        # end; DSPy runs start and end on the same thread/task, so reset is valid.
        frame["_cv_token"] = _current_interpreter_tool_frame.set(frame)

    def on_interpreter_tool_call_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: BaseException | None = None,
    ) -> None:
        """Close an interpreter tool-call frame; synthesize a TOOL span if needed."""
        frame = self._interpreter_tool_frames.pop(call_id, None)
        if frame is None:
            return
        token = frame.pop("_cv_token", None)
        if token is not None:
            try:
                _current_interpreter_tool_frame.reset(token)
            except ValueError:
                # Reset from a different context than the set (should not happen —
                # DSPy pairs start/end on one thread); leave the contextvar as is.
                pass

        # A real dspy.Tool already emitted its span for this call; one TOOL span
        # is enough, so suppress the synthesized row.
        if frame["had_real_tool"]:
            return

        # A builtin (llm_query / llm_query_batched) fired no tool hook, so give it
        # the visibility it would otherwise lack: a synthesized TOOL span.
        parent: OpenSpan | None = frame["parent_span"]
        trace: StartedTrace = frame["trace"]
        span = trace.open_span(
            f"Tool.{frame['tool_name']}",
            models.SpanType.TOOL,
            parent=parent if parent is not None and parent.trace_id == trace.trace_id else None,
            at=frame["start_time"],
        )
        span.max_input_size = self._max_input_field_size
        span.max_output_size = self._max_output_field_size
        span.attributes["tool.name"] = str(frame["tool_name"])
        span.attributes["tool.synthesized"] = "true"

        if self._capture_inputs and frame["inputs"]:
            span.set_inputs(
                helpers.clean_inputs({"kwargs": frame["inputs"]}, _get_dspy()[0], self._max_input_field_size)
            )

        if not exception and self._capture_outputs and outputs is not None:
            span.set_outputs(helpers.truncate_outputs(outputs, self._max_output_field_size))

        self._report_span(span.close(error=exception))

    def on_interpreter_startup_start(self, call_id: str, instance: Any, inputs: dict[str, Any]) -> None:
        """Mark interpreter startup (Deno spawn + Pyodide boot) start."""
        del instance, inputs  # DSPy keyword-calls this hook; only call_id is needed
        self._interpreter_lifecycle_starts[call_id] = datetime.now(timezone.utc)

    def on_interpreter_startup_end(
        self, call_id: str, outputs: Any | None, exception: BaseException | None = None
    ) -> None:
        """Fold interpreter cold-start duration into the enclosing span."""
        del outputs, exception  # a lifecycle event carries no outputs to record
        self._fold_lifecycle_duration(call_id, "interpreter.startup_ms")

    def on_interpreter_shutdown_start(self, call_id: str, instance: Any, inputs: dict[str, Any]) -> None:
        """Mark interpreter shutdown start."""
        del instance, inputs  # DSPy keyword-calls this hook; only call_id is needed
        self._interpreter_lifecycle_starts[call_id] = datetime.now(timezone.utc)

    def on_interpreter_shutdown_end(
        self, call_id: str, outputs: Any | None, exception: BaseException | None = None
    ) -> None:
        """Fold interpreter shutdown duration into the enclosing span."""
        del outputs, exception  # a lifecycle event carries no outputs to record
        self._fold_lifecycle_duration(call_id, "interpreter.shutdown_ms")

    def _fold_lifecycle_duration(self, call_id: str, attr: str) -> None:
        """Record a lifecycle event's duration as an attribute on the enclosing span.

        No span of its own — two lifecycle rows per RLM turn would bury the tree.
        An event with no enclosing span (a pooled pre-warm, or a shutdown after the
        program call already ended) is dropped: it has nothing to attach to.
        """
        start = self._interpreter_lifecycle_starts.pop(call_id, None)
        if start is None:
            return
        span = context.get_current_span()
        if span is None:
            return
        ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        span.attributes[attr] = f"{ms:.1f}"


class CmpndCallback(_ModuleMixin, _LMMixin, _AdapterMixin, _ToolMixin, _InterpreterMixin):
    """
    DSPy callback for cmpnd observability.

    Captures execution data from DSPy modules, LM calls, adapters,
    and tools, building a hierarchical trace structure.

    Example:
        >>> import dspy
        >>> import cmpnd
        >>>
        >>> cmpnd.configure(api_key="ct_xxx")
        >>> dspy.configure(callbacks=[cmpnd.CmpndCallback()])
    """

    def __getattr__(self, name: str) -> Any:
        """Absorb the DSPy callback hooks this SDK does not instrument.

        DSPy resolves a handler with a bare ``getattr(callback, "on_…")`` and
        has no guard for a callback that omits one, so every hook DSPy adds
        turns each dispatch into an ``AttributeError`` it catches and logs as a
        warning — one per interpreter call, one per ``compile()``. DSPy 3.3.1
        added ten that way (``on_interpreter_*`` for the code interpreter,
        ``on_compile_*`` for optimizers), and later releases will add more.

        So answer any hook the installed DSPy declares with a no-op instead of
        chasing its releases. Names DSPy does not declare still raise, which
        keeps a misspelled handler here an error rather than a silent no-op.
        This sits on the leaf class rather than ``_CallbackBase`` so the mixins,
        where the instrumented handlers live, keep strict attribute checking.
        """
        if name.startswith("on_") and _dspy_declares_hook(name):
            if name not in _reported_unhandled_hooks:
                _reported_unhandled_hooks.add(name)
                logger.debug("DSPy callback hook %s is not instrumented by cmpnd; ignoring it.", name)
            return _ignore_hook
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

    def on_evaluate_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Delegate to EvalHandler."""
        self._eval_handler.on_evaluate_start(call_id, instance, inputs)

    def on_evaluate_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        """Delegate to EvalHandler."""
        self._eval_handler.on_evaluate_end(call_id, outputs, exception)
