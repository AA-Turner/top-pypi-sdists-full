"""In-process engine LLM token accumulation for benchmarks."""

from __future__ import annotations

import math
import threading
from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass, field
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Dict, Iterator, Optional

import structlog

from rasa.shared.providers.llm.llm_response import LLMUsage
from rasa.shared.utils.constants import LANGFUSE_METADATA_SESSION_ID
from rasa.utils.feature_flags import FeatureFlag, is_enabled

CALL_TYPE_UNKNOWN = "unknown"
CALL_TYPE_MAIN_ORCHESTRATOR = "main_orchestrator"
CALL_TYPE_REPHRASE = "rephrase"
CALL_TYPE_CONFIRM_REPHRASE = "confirm_rephrase"
CALL_TYPE_SKILL_RETRIEVAL_EMBEDDING = "skill_retrieval_embedding"
CALL_TYPE_KNOWLEDGE_EMBEDDING = "knowledge_embedding"
EVAL_ROLE_SIMULATOR = "simulator"
EVAL_ROLE_JUDGE = "judge"
# cost_status on the snapshot. Distinct from status, which means the
# conversation was found. complete means every recorded call had a price.
COST_STATUS_COMPLETE = "complete"
COST_STATUS_INCOMPLETE = "incomplete"
_PRICE_PROVIDER = "litellm"

engine_token_session_id: ContextVar[Optional[str]] = ContextVar(
    "engine_token_session_id", default=None
)
engine_call_type: ContextVar[Optional[str]] = ContextVar(
    "engine_call_type", default=None
)
evaluation_usage: ContextVar[Optional["_EvaluationUsage"]] = ContextVar(
    "evaluation_usage", default=None
)
evaluation_role: ContextVar[Optional[str]] = ContextVar("evaluation_role", default=None)
structlogger = structlog.get_logger()


@dataclass
class _UsageTotals:
    prompt: int = 0
    completion: int = 0
    cached: int = 0
    cache_write: int = 0
    total: int = 0
    generations: int = 0
    cost: float = 0.0
    unpriced: int = 0


@dataclass
class _SessionUsage:
    totals: _UsageTotals = field(default_factory=_UsageTotals)
    buckets: Dict[str, Dict[str, _UsageTotals]] = field(default_factory=dict)


@dataclass
class _EvaluationUsage:
    """Simulator and judge totals for one eval run.

    ``groups`` maps a role to one row per served model string. The lock
    covers those rows when two judge calls finish together.
    """

    groups: Dict[str, Dict[str, _UsageTotals]] = field(default_factory=dict)
    _group_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)


_lock = threading.Lock()
_store: Dict[str, _SessionUsage] = {}


def is_collection_enabled() -> bool:
    """Return whether hidden sim/eval collection is enabled."""
    # Cost stays out of the eval testing guide while this flag is off.
    # When extended eval is finalized and the flag is removed, add the
    # engine_tokens and evaluation_tokens notes there. evaluation_tokens is
    # the simulator and the judge, separate from engine_tokens. Both are a
    # list price, the bundled table can be stale, null means unpriced, and
    # 0.0 is a real zero.
    return is_enabled(FeatureFlag.SIM_EVAL_EXTENDED)


@contextmanager
def bind_engine_token_session(session_id: str) -> Iterator[None]:
    """Bind the active conversation id for LiteLLM usage recording."""
    if not is_collection_enabled() or not session_id:
        yield
        return
    token: Token[Optional[str]] = engine_token_session_id.set(session_id)
    try:
        yield
    finally:
        engine_token_session_id.reset(token)


@contextmanager
def bind_engine_call_type(call_type: str) -> Iterator[None]:
    """Bind the call type shared by the trace span and the token collector.

    Unset means :data:`CALL_TYPE_UNKNOWN`. The binding stays active when
    collection is off, because the span still needs the same label.
    """
    if not call_type:
        yield
        return
    token: Token[Optional[str]] = engine_call_type.set(call_type)
    try:
        yield
    finally:
        engine_call_type.reset(token)


def current_engine_call_type() -> Optional[str]:
    """Return the bound call type, or ``None`` when no call site set one."""
    return engine_call_type.get()


@contextmanager
def bind_evaluation_usage() -> Iterator[_EvaluationUsage]:
    """Bind the accumulator for one eval run.

    Recorded calls land here only when :func:`bind_evaluation_role` is also
    active. An engine session bound at the same time still updates the
    engine store.
    """
    run = _EvaluationUsage()
    token = evaluation_usage.set(run)
    try:
        yield run
    finally:
        evaluation_usage.reset(token)


@contextmanager
def bind_evaluation_role(role: str) -> Iterator[None]:
    """Label recorded calls as ``simulator`` or ``judge`` for the current task."""
    if not role:
        yield
        return
    token = evaluation_role.set(role)
    try:
        yield
    finally:
        evaluation_role.reset(token)


def evaluation_token_snapshot(run: _EvaluationUsage) -> Dict[str, Any]:
    """Return the eval-run cost groups.

    A role with no calls is omitted. ``cost`` is null when any recorded call
    was unpriced. A group whose own calls were priced still shows its cost.
    """
    with run._group_lock:
        combined = _UsageTotals()
        payload: Dict[str, Any] = {}
        for role, models in run.groups.items():
            if not models:
                continue
            payload[role] = [
                _bucket_fields(model, totals) for model, totals in models.items()
            ]
            for totals in models.values():
                _fold_totals(combined, totals)
        payload["cost"] = _reported_cost(combined)
        payload["cost_status"] = (
            COST_STATUS_INCOMPLETE if combined.unpriced else COST_STATUS_COMPLETE
        )
        payload["price_source"] = _price_source()
        return payload


def _resolve_session_id(
    *, litellm_kwargs: Optional[Dict[str, Any]] = None
) -> Optional[str]:
    session = engine_token_session_id.get()
    if session:
        return session
    if not litellm_kwargs:
        return None
    metadata = litellm_kwargs.get("metadata") or {}
    if isinstance(metadata, dict):
        value = metadata.get(LANGFUSE_METADATA_SESSION_ID)
        if value:
            return str(value)
    return None


def _counts_payload(totals: _UsageTotals) -> Dict[str, int]:
    return {
        "prompt": totals.prompt,
        "completion": totals.completion,
        "cached": totals.cached,
        "cache_write": totals.cache_write,
        "total": totals.total,
        "generations": totals.generations,
    }


def _accepted_cost(cost: Optional[float]) -> Optional[float]:
    """Return a finite non-negative USD amount, or ``None`` when unpriced.

    LiteLLM's ``completion_cost`` returns US dollars. The price table has
    no currency field. A negative amount is rejected so it cannot understate
    the conversation total.
    """
    if isinstance(cost, bool) or not isinstance(cost, (int, float)):
        return None
    value = float(cost)
    if not math.isfinite(value) or value < 0:
        return None
    return value


def _add_usage(totals: _UsageTotals, usage: LLMUsage, cost: Optional[float]) -> None:
    totals.prompt += usage.prompt_tokens
    totals.completion += usage.completion_tokens
    totals.cached += usage.cached_tokens
    totals.cache_write += usage.cache_write_tokens
    totals.total += usage.total_tokens
    totals.generations += 1
    if cost is None:
        totals.unpriced += 1
        return
    totals.cost += cost


def _fold_totals(into: _UsageTotals, other: _UsageTotals) -> None:
    into.prompt += other.prompt
    into.completion += other.completion
    into.cached += other.cached
    into.cache_write += other.cache_write
    into.total += other.total
    into.generations += other.generations
    into.cost += other.cost
    into.unpriced += other.unpriced


def _record_evaluation_call(usage: LLMUsage, model: str, cost: Optional[float]) -> None:
    run = evaluation_usage.get()
    role = evaluation_role.get()
    if run is None or not role:
        return
    with run._group_lock:
        models = run.groups.setdefault(role, {})
        bucket = models.setdefault(model, _UsageTotals())
        _add_usage(bucket, usage, cost)


def _reported_cost(totals: _UsageTotals) -> Optional[float]:
    """Return the summed dollars, or ``None`` when any call was unpriced.

    A partial sum would understate the row, so priced dollars stay internal
    until every call in the row has a price.
    """
    if totals.unpriced:
        return None
    return totals.cost


def _bucket_fields(model: str, totals: _UsageTotals) -> Dict[str, Any]:
    return {"model": model, **_counts_payload(totals), "cost": _reported_cost(totals)}


def _by_call_type_payload(
    buckets: Dict[str, Dict[str, _UsageTotals]],
) -> Dict[str, Any]:
    return {
        call_type: [_bucket_fields(model, totals) for model, totals in models.items()]
        for call_type, models in buckets.items()
    }


def _priced_model_name(response: Any) -> Optional[str]:
    model = getattr(response, "model", None)
    if isinstance(model, str):
        return model
    return None


def _price_source() -> Dict[str, str]:
    try:
        litellm_version = version(_PRICE_PROVIDER)
    except PackageNotFoundError:
        litellm_version = "unknown"
    return {"provider": _PRICE_PROVIDER, "version": litellm_version}


def _snapshot_payload(
    *,
    session_id: str,
    status: str,
    session: Optional[_SessionUsage] = None,
) -> Dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    if session is None:
        counts = _counts_payload(_UsageTotals())
        buckets: Dict[str, Dict[str, _UsageTotals]] = {}
    else:
        counts = _counts_payload(session.totals)
        buckets = session.buckets
    payload: Dict[str, Any] = {
        "status": status,
        "session_id": session_id,
        **counts,
    }
    if session is not None:
        payload["cost"] = _reported_cost(session.totals)
        payload["cost_status"] = (
            COST_STATUS_INCOMPLETE if session.totals.unpriced else COST_STATUS_COMPLETE
        )
        payload["price_source"] = _price_source()
    payload["by_call_type"] = _by_call_type_payload(buckets)
    payload["fetched_at"] = fetched_at
    return payload


def price_litellm_response(response: Any) -> Optional[float]:
    """Price one LiteLLM response in USD.

    ``completion_cost`` raises when the model is missing from the price
    table. ``None`` leaves the call unpriced, and the caller still records
    the tokens. Collection off skips pricing.
    """
    if response is None or not is_collection_enabled():
        return None
    try:
        from litellm import completion_cost

        return _accepted_cost(completion_cost(completion_response=response))
    except Exception as exc:
        # A missing price must not fail the user-facing turn.
        structlogger.warning(
            "engine_token_usage.price_failed",
            error_type=type(exc).__name__,
            model=_priced_model_name(response),
        )
        return None


def record_engine_token_usage(
    usage: Optional[LLMUsage],
    *,
    model: Optional[str] = None,
    litellm_kwargs: Optional[Dict[str, Any]] = None,
    cost: Optional[float] = None,
) -> None:
    """Accumulate provider-reported usage for the active conversation.

    Cached reads and cache writes are summed on their own fields. ``total``
    stays prompt plus completion, because those counts are already inside
    the prompt tokens. ``usage`` is ``None`` when a response carried no usage
    payload at all (for example a text-completion call some providers return
    without one); that call contributes nothing to the totals.

    The same counts are added to the bound call type. A call with no label
    lands in :data:`CALL_TYPE_UNKNOWN`. One call type holds one row per model.

    ``cost`` is the dollar price of this call. ``None``, and any non-finite
    value, leave the call unpriced. One unpriced call makes the conversation
    ``cost`` null. Dollars already stored on a fully priced bucket stay.

    When an eval run and a role are bound, the same call is also added to
    that run. This still happens when no engine session is bound.
    """
    if not is_collection_enabled():
        return
    if usage is None or not usage.has_tokens():
        return
    priced = _accepted_cost(cost)
    _record_evaluation_call(usage, model or "", priced)
    session_id = _resolve_session_id(litellm_kwargs=litellm_kwargs)
    if not session_id:
        return
    call_type = engine_call_type.get() or CALL_TYPE_UNKNOWN
    model_name = model or ""
    with _lock:
        session = _store.setdefault(session_id, _SessionUsage())
        _add_usage(session.totals, usage, priced)
        models = session.buckets.setdefault(call_type, {})
        bucket = models.setdefault(model_name, _UsageTotals())
        _add_usage(bucket, usage, priced)


def get_engine_token_usage(session_id: str) -> Dict[str, Any]:
    """Return accumulated usage for one conversation id.

    ``status`` is ``complete`` when the conversation has recorded calls.
    ``cost_status`` is separate: ``complete`` only when every recorded call
    carried a price.
    """
    if not is_collection_enabled():
        return _snapshot_payload(session_id=session_id, status="not_found")
    with _lock:
        session = _store.get(session_id)
        if session is None or session.totals.generations <= 0:
            return _snapshot_payload(session_id=session_id, status="not_found")
        # A concurrent record mutates these same dicts. Building the payload
        # under the lock keeps the bucket list aligned with the totals.
        return _snapshot_payload(
            session_id=session_id, status="complete", session=session
        )


def pop_engine_token_usage(session_id: str) -> None:
    """Drop accumulated usage when a conversation tracker is deleted."""
    if not is_collection_enabled():
        return
    with _lock:
        _store.pop(session_id, None)


def clear_engine_token_store() -> None:
    """Clear the in-memory store. Intended for tests."""
    with _lock:
        _store.clear()
