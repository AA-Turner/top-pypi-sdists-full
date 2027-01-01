"""Bitfab client for provider-based API calls."""

from __future__ import annotations

import asyncio
import contextlib
import copy
import enum
import functools
import inspect
import json
import logging
import math
import os
import re
import sys
import threading
import time
import urllib.parse
import uuid
import warnings
import weakref
from collections.abc import Awaitable, Callable, Collection, Mapping, Sequence
from contextvars import ContextVar
from typing import (
    TYPE_CHECKING,
    Any,
    Literal,
    TypedDict,
    TypeVar,
    Union,
    cast,
    get_args,
)

from typing_extensions import ParamSpec

from bitfab import (
    baml_auto_trace,
    google_calls,
    jev,
    patch_points,
    provider_calls,
    service_calls,
    service_hooks,
    subtree,
)
from bitfab.assertions import AssertionsClient
from bitfab.baml import run_function_with_baml
from bitfab.cache_write_tokens import openai_cache_write_tokens
from bitfab.categories import CategoriesClient
from bitfab.client_patching import node_owns_next_call, node_stream_slot
from bitfab.commit_ref import CommitRef, current_commit_ref, start_commit_ref_resolution
from bitfab.constants import (
    DEFAULT_SERVICE_URL,
    REPLAY_API_KEY_ENV,
    _replay_context,
    _seed_context,
    _submit_origin,
    replay_item_running,
)
from bitfab.datasets import DatasetsClient
from bitfab.db_snapshot import DbSnapshotRef, build_snapshot_ref
from bitfab.error_chain import describe_error
from bitfab.experiment_id import resolve_experiment_id
from bitfab.experiments import ExperimentsClient
from bitfab.github_sandbox import READ_WHOLE_OBJECT as GITHUB_READ_WHOLE_OBJECT
from bitfab.http import (
    ApiKeyInput,
    HttpClient,
    flush_traces,
)
from bitfab.integration_fixture import (
    create_integration_fixture_context,
    has_integration_fixture,
)
from bitfab.invariants import InvariantsClient
from bitfab.mock_matching import (
    MATCHER,
    OTHER_ARGUMENTS,
    VariantChain,
    counter_key,
    extend_variant_chain,
)
from bitfab.mock_override import (
    NO_MOCK_OVERRIDE,
    MockOverride,
    MockOverrideCtx,
    MockOverrideInput,
    MockOverrideResolver,
    MockSource,
    MockTarget,
    MockValue,
    NodeMatcher,
    SpanNodeMeta,
)
from bitfab.organization_members import OrganizationMembersClient
from bitfab.payload_budget import MAX_COMPRESSIBLE_SPAN_CARRIER_BYTES
from bitfab.postgres_calls import note_database_env_key
from bitfab.properties import PropertiesClient
from bitfab.recorded_states import (
    flush_recorded_states,
    recorded_state_versions,
    trace_finished,
)
from bitfab.replay import (  # noqa: F401 - re-export
    _CONCURRENCY_UNSET,
    AdaptContext,
    CodeChangeFile,
    CodeChangeType,
    MockStrategy,
    ProcessLauncher,
    ReplayConcurrency,
    ReplayExperimentStart,
    ReplayItem,
    ReplayItemFinishProgress,
    ReplayItemStartProgress,
    ReplayProgress,
    ReplayResult,
    ReseedResult,
    _ConcurrencyUnset,
    _deserialize_inputs,
    _in_replay_item,
    _in_seed_scope,
    _resolve_replay_fn,
)
from bitfab.replay import replay as _run_replay
from bitfab.replay_branch import DbBranchOptions, ReplayBranch
from bitfab.replay_failures import MissingRecordingError
from bitfab.replay_interrupt import ReplayInterrupt
from bitfab.running_trace import while_function_runs
from bitfab.sandbox import (
    SANDBOX_FIXTURE_PREFIX,
    SANDBOX_SESSION_KEY,
    Sandbox,
    SandboxSession,
    SandboxStartCtx,
    current_session,
    is_live_sandbox,
    leaves_calls_to_the_service,
    seeding_session,
    sends_for_real,
    serves_recording_in_seed,
)
from bitfab.sandbox_modes import (
    SANDBOX_RECORDING_CONTEXT_KEY,
    SandboxModeSetting,
    SandboxSetting,
    resolve_client_sandboxes,
    seed_sandboxes,
)
from bitfab.sandbox_stores import SandboxStoresClient, write_sandbox_stores
from bitfab.selective_replay import SelectiveReplayOptions, json_fingerprint
from bitfab.serialize import (
    exceeds_readable_budget,
    plain_json_shape,
    to_json_safe,
    too_large_reason,
)
from bitfab.shared_span_content import (
    InputContent,
    OutputContent,
    SharedSpanContent,
    plain_json_input,
    plain_json_output,
)
from bitfab.simulation_plan import (
    CONTENT_OFF_KEY,
    DECLARED_IN_CODE_FIELD,
    ROOT_TRACE_FUNCTION_KEY_FIELD,
    SimulationPlan,
)
from bitfab.span_meta import InputMeta, build_output_meta, restore_output
from bitfab.span_origin import (
    FRAMEWORK_INSTRUMENTATIONS,
    SpanInstrumentation,
    claim_replay_root,
    make_span_origin,
    offer_replay_root,
)
from bitfab.span_tree import SPAN_SHAPE_FIELD, span_shape_of
from bitfab.spans import SpansClient
from bitfab.stable_ids import next_stable_span_id, stable_trace_id
from bitfab.stream_finalization import StreamFinalizationError
from bitfab.thread_propagation import install as install_thread_propagation
from bitfab.timestamp import now_iso_timestamp
from bitfab.trace_metadata import (
    caller_trace_metadata,
    record_caller_trace_metadata,
    retire_trace_metadata,
)
from bitfab.trace_payload import RAW_TRACE_KEY
from bitfab.traces import TracesClient
from bitfab.unrecorded_tools import (
    LIVE_TOOL_SPAN_KEY,
    LIVE_TOOLS_KEY,
    MAX_RECORDED_CALLS_SHOWN,
    NEXT_RECORDED,
    NEXT_RECORDED_SPAN_KEY,
    NEXT_RECORDED_TOOLS_KEY,
    PLACEHOLDER_SPAN_KEY,
    UNRECORDED_TOOLS_KEY,
    MockToolsOnReplay,
    ToolFallback,
    record_tool_name,
    recorded_calls_description,
    shown_arguments,
)
from bitfab.verdicts import VerdictsClient
from bitfab.warn_once import warn_once

if TYPE_CHECKING:
    from bitfab.browserbase import BitfabBrowserbaseIntegration
    from bitfab.langgraph_integration import BitfabLangGraphIntegration
    from bitfab.livekit_agents import BitfabLiveKitIntegration

# Cap on the human-readable input/output JSON size sent to the server.
# Mirrors _MAX_SERIALIZED_BYTES in serialize.py, which is the whole-span budget:
# a single field may use all of it, and enforce_payload_budget trims the total
# once every field is in. Once either input or output crosses this threshold we
# replace it with a stub so the span still ships.
_MAX_HUMAN_PAYLOAD_BYTES = MAX_COMPRESSIBLE_SPAN_CARRIER_BYTES

CAPTURE_ENABLED_ENV = "BITFAB_CAPTURE_ENABLED"
MAX_CAPTURED_SUBTREE_SPANS_ENV = "BITFAB_MAX_CAPTURED_SUBTREE_SPANS"

DISABLED_INTEGRATIONS_ENV = "BITFAB_DISABLED_INTEGRATIONS"
ENABLED_INTEGRATIONS_ENV = "BITFAB_ENABLED_INTEGRATIONS"
RUNS_FOR_REAL = ("real",)
CONTENT_WITHHELD_KEY = "content_withheld_while_integration_off"
OFF_BY_DEFAULT_INTEGRATIONS = frozenset(
    {"gmail", "github", "linear", "slack", "jira", "notion"}
)
KNOWN_INTEGRATIONS = provider_calls.INTEGRATION_NAMES | OFF_BY_DEFAULT_INTEGRATIONS
RECORDING_MODES: dict[str, tuple[str, ...]] = {"github": (GITHUB_READ_WHOLE_OBJECT,)}
_TRUE_ENV_VALUES = frozenset({"1", "true", "yes"})
_FALSE_ENV_VALUES = frozenset({"0", "false", "no"})


def read_positive_int_env(name: str) -> int | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value > 0 else None


def _integration_names_from_env(name: str, known: frozenset[str]) -> set[str]:
    raw = os.environ.get(name, "")
    names = {part.strip().lower() for part in raw.split(",") if part.strip()}
    unknown = sorted(names - known)
    if unknown:
        warn_once(
            f"unknown-integrations:{name}:{','.join(unknown)}",
            f"{name} names {', '.join(unknown)}, "
            f"which the SDK does not know; ignoring it. Known integrations are "
            f"{', '.join(sorted(known))}.",
        )
    return names & known


def resolve_integrations(
    integrations: Mapping[str, bool | str] | None,
    recorded_by_sandboxes: Collection[str] = (),
) -> tuple[frozenset[str], frozenset[str]]:
    known = KNOWN_INTEGRATIONS
    in_code = dict(integrations or {})
    unknown = sorted(set(in_code) - known)
    if unknown:
        raise ValueError(
            f"Bitfab(integrations=...) got {', '.join(unknown)}; "
            f"known integrations are {', '.join(sorted(known))}."
        )
    for name, setting in in_code.items():
        modes = RECORDING_MODES.get(name, ())
        if isinstance(setting, str) and setting not in modes:
            allowed = ", ".join(repr(mode) for mode in modes)
            raise ValueError(
                f"Bitfab(integrations={{{name!r}: ...}}) takes True, False"
                f"{', or ' + allowed if modes else ''}; got {setting!r}."
            )
    turned_off = _integration_names_from_env(DISABLED_INTEGRATIONS_ENV, known)
    turned_on = _integration_names_from_env(ENABLED_INTEGRATIONS_ENV, known)
    disabled: set[str] = set()
    off_by_default: set[str] = set()
    for name in known:
        if name in recorded_by_sandboxes:
            continue
        if name in in_code:
            if not in_code[name]:
                disabled.add(name)
        elif name in turned_off:
            disabled.add(name)
        elif name in OFF_BY_DEFAULT_INTEGRATIONS and name not in turned_on:
            disabled.add(name)
            off_by_default.add(name)
    return frozenset(disabled), frozenset(off_by_default)


def resolve_disabled_integrations(
    integrations: Mapping[str, bool | str] | None,
) -> frozenset[str]:
    return resolve_integrations(integrations)[0]


def resolve_integration_modes(
    integrations: Mapping[str, bool | str] | None,
) -> dict[str, str]:
    return {
        name: setting
        for name, setting in (integrations or {}).items()
        if isinstance(setting, str)
    }


def read_boolean_env(name: str) -> bool | None:
    """Read a boolean environment variable, returning None when it is unset,
    empty, or spelled in a way we do not recognize, so the caller keeps its own
    default."""
    raw = os.environ.get(name)
    if raw is None:
        return None
    value = raw.strip().lower()
    if value == "":
        return None
    if value in _TRUE_ENV_VALUES:
        return True
    if value in _FALSE_ENV_VALUES:
        return False
    warn_once(
        f"unrecognized-boolean-env:{name}",
        f'{name}="{raw}" is not 0 or 1; ignoring it.',
    )
    return None


def _safe_type_name(value: Any) -> str:
    try:
        return type(value).__qualname__
    except Exception:
        return "unknown"


def _too_large_stub(value: Any) -> str:
    return f"<unserializable: {_safe_type_name(value)} ({too_large_reason(_MAX_HUMAN_PAYLOAD_BYTES)})>"


def _sized_stub(stub: str) -> tuple[str, int]:
    return stub, len(json.dumps(stub))


def _sized_payload(value: Any) -> tuple[Any, int]:
    try:
        size = len(json.dumps(value, default=str))
    except Exception:
        return _sized_stub(
            f"<unserializable: {_safe_type_name(value)} (json_dumps_failed)>"
        )
    if size > _MAX_HUMAN_PAYLOAD_BYTES:
        return _sized_stub(
            f"<unserializable: {_safe_type_name(value)} (too_large_{size}_bytes)>"
        )
    return value, size


# Type variables for generic function signatures
P = ParamSpec("P")
T = TypeVar("T")

# Sentinel for register_mock_override's ordered form, so an explicit
# value=None (a legitimate flat override output) is distinguishable from
# "no value passed" (the single-arg object form).
_REGISTER_VALUE_UNSET: Any = object()

# Span types matching the backend enum
SpanType = Literal["llm", "agent", "function", "guardrail", "handoff", "custom"]
SPAN_TYPES: tuple[SpanType, ...] = get_args(SpanType)
CaptureWhen = Literal["always", "nested"]
CaptureSurface = Literal["opt-in", "opt-out", "either"]


# Context entry - each entry is a dict with multiple key-value pairs
ContextEntry = dict[str, Any]


# --- BAML Collector support for wrap_baml ---

_baml_collector_class: Any = None
_baml_collector_loaded: bool = False


def _rebuild_sequence(value: list[Any] | tuple[Any, ...], items: list[Any]) -> Any:
    if isinstance(value, list):
        return items
    if hasattr(value, "_make"):
        with contextlib.suppress(Exception):
            return type(value)._make(items)
    if type(value) is not tuple:
        with contextlib.suppress(Exception):
            return type(value)(items)
    return tuple(items)


def _load_baml_collector_class() -> Any:
    global _baml_collector_class, _baml_collector_loaded
    if _baml_collector_loaded:
        return _baml_collector_class
    try:
        from baml_py import Collector

        _baml_collector_class = Collector
    except ImportError:
        _baml_collector_class = None
    _baml_collector_loaded = True
    return _baml_collector_class


def _hidden_original(original_code: Any) -> Any:
    session = subtree.current_session()
    if session is None or original_code is None:
        return contextlib.nullcontext()
    return subtree.suppressed_node(original_code, session, all_sessions=True)


def _renamed_run(run: Any, method_name: str, span_name: str) -> Any:
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        run.__code__ = run.__code__.replace(co_name=method_name, co_qualname=span_name)
    return run


def _elapsed_ms(started_at: float) -> int:
    return round((time.monotonic() - started_at) * 1000)


def _build_jev_auto_run(
    span_name: str, original: Callable[..., Any]
) -> Callable[..., Any]:
    original_code = getattr(original, "__code__", None)

    if inspect.iscoroutinefunction(original):

        async def run(self: Any, *args: Any, **kwargs: Any) -> Any:
            span = get_current_span()
            started_at = time.monotonic()
            with _hidden_original(original_code):
                reply = await original(self, *args, **kwargs)
            jev.record_auto_traced_reply(span, reply, _elapsed_ms(started_at))
            return reply

    else:

        def run(self: Any, *args: Any, **kwargs: Any) -> Any:
            span = get_current_span()
            started_at = time.monotonic()
            with _hidden_original(original_code):
                reply = original(self, *args, **kwargs)
            jev.record_auto_traced_reply(span, reply, _elapsed_ms(started_at))
            return reply

    return _renamed_run(run, jev.SYSTEM_ONE, span_name)


def _build_provider_auto_run(
    call: provider_calls.ProviderCall, span_name: str, original: Callable[..., Any]
) -> Callable[..., Any]:
    original_code = getattr(original, "__code__", None)

    if provider_calls.is_async_create(original):

        async def run(self: Any, *args: Any, **kwargs: Any) -> Any:
            span = get_current_span()
            started_at = time.monotonic()
            with _hidden_original(original_code):
                response = await original(self, *args, **kwargs)
            body = await provider_calls.parsed_body_async(response)
            provider_calls.record_auto_traced_completion(
                call, span, kwargs, body, _elapsed_ms(started_at)
            )
            return response

    else:

        def run(self: Any, *args: Any, **kwargs: Any) -> Any:
            span = get_current_span()
            started_at = time.monotonic()
            with _hidden_original(original_code):
                response = original(self, *args, **kwargs)
            provider_calls.record_auto_traced_completion(
                call, span, kwargs, response, _elapsed_ms(started_at)
            )
            return response

    return _renamed_run(run, call.method, span_name)


def _record_baml_collector(collector: Any) -> None:
    try:
        prompt = _extract_prompt_from_collector(collector)
        if prompt:
            get_current_span().set_prompt(prompt)
        metadata = _extract_context_from_collector(collector)
        if metadata:
            get_current_span().add_context(metadata)
    except Exception:
        pass


def _parse_http_body(raw_body: Any) -> dict[str, Any] | None:
    """Parse an HTTP body from a BAML Collector call into a dict.

    The body may be a plain ``str`` (older baml-py) or an ``HTTPBody`` object
    (baml-py >= 0.219) which exposes ``.json()`` / ``.text`` helpers.
    """
    if raw_body is None:
        return None
    # HTTPBody object - prefer .json() which returns a dict directly
    json_fn = getattr(raw_body, "json", None)
    if callable(json_fn):
        result = json_fn()
        return result if isinstance(result, dict) else None
    # Plain string fallback
    if isinstance(raw_body, str):
        parsed = json.loads(raw_body)
        return parsed if isinstance(parsed, dict) else None
    return None


def _extract_prompt_from_collector(collector: Any) -> str | None:
    try:
        last_log = collector.last
        if last_log is None:
            return None
        calls = getattr(last_log, "calls", []) or []
        selected_call = next(
            (c for c in calls if getattr(c, "selected", False)),
            calls[0] if calls else None,
        )
        if selected_call is None:
            return None
        http_request = getattr(selected_call, "http_request", None)
        if http_request is None:
            return None
        body = _parse_http_body(getattr(http_request, "body", None))
        if not isinstance(body, dict):
            return None
        messages = body.get("messages")
        if not isinstance(messages, list) or not messages:
            return None
        rendered = []
        for msg in messages:
            if isinstance(msg, dict) and "role" in msg:
                content = msg.get("content", "")
                rendered.append(
                    {
                        "role": msg["role"],
                        "content": content
                        if isinstance(content, str)
                        else json.dumps(content),
                    }
                )
        if rendered:
            return json.dumps(rendered)
        return None
    except Exception:
        return None


def _reported_cost_of(call: Any) -> float | None:
    try:
        http_response = getattr(call, "http_response", None)
        body = _parse_http_body(getattr(http_response, "body", None))
        usage = body.get("usage") if isinstance(body, dict) else None
        cost = usage.get("cost") if isinstance(usage, dict) else None
        if isinstance(cost, bool) or not isinstance(cost, (int, float)):
            return None
        return float(cost) if math.isfinite(cost) else None
    except Exception:
        return None


_MODEL_IN_URL = re.compile(r"/models?/([^/:?]+)")


def _model_from_url(url: Any) -> str | None:
    if not isinstance(url, str):
        return None
    match = _MODEL_IN_URL.search(url)
    return urllib.parse.unquote(match.group(1)) if match else None


def _string_field(body: Any, key: str) -> str | None:
    value = body.get(key) if isinstance(body, dict) else None
    return value if isinstance(value, str) and value else None


def _body_or_none(raw_body: Any) -> dict[str, Any] | None:
    try:
        return _parse_http_body(raw_body)
    except Exception:
        return None


def _model_of(call: Any) -> str | None:
    http_request = getattr(call, "http_request", None)
    http_response = getattr(call, "http_response", None)
    request_body = _body_or_none(getattr(http_request, "body", None))
    response_body = _body_or_none(getattr(http_response, "body", None))
    return (
        _string_field(request_body, "model")
        or _string_field(response_body, "model")
        or _string_field(response_body, "modelVersion")
        or _model_from_url(getattr(http_request, "url", None))
    )


_TOKEN_USAGE_KEYS = (
    "inputTokens",
    "outputTokens",
    "cachedInputTokens",
    "cacheWriteInputTokens",
    "cacheWriteExtendedInputTokens",
    "reasoningTokens",
)


_PROVIDERS_LEAVING_CACHE_OUT_OF_INPUT = frozenset({"anthropic", "aws-bedrock"})
_PROVIDERS_CHARGING_FOR_CACHE_WRITES = _PROVIDERS_LEAVING_CACHE_OUT_OF_INPUT | {
    "openai",
    "openai-responses",
    "azure-openai",
}


def _cache_writes_unread(response: Any, call: Any, context: dict[str, Any]) -> bool:
    return (
        not isinstance(response, dict)
        and getattr(call, "provider", None) in _PROVIDERS_CHARGING_FOR_CACHE_WRITES
        and any(key in context for key in _TOKEN_USAGE_KEYS)
    )


def _streamed_response(call: Any) -> Any:
    sse_responses = getattr(call, "sse_responses", None)
    if not callable(sse_responses):
        return None
    try:
        parsed = [_body_or_none(event.text) for event in sse_responses() or []]
        events = [event for event in parsed if event is not None]
        return provider_calls.anthropic_stream_summary(
            events
        ) or provider_calls.openai_stream_usage(events)
    except Exception:
        return None


def _baml_input_tokens(usage: Any, call: Any, cached: Any) -> Any:
    input_tokens = getattr(usage, "input_tokens", None) or getattr(
        getattr(call, "usage", None), "input_tokens", None
    )
    if (
        input_tokens is None
        or getattr(call, "provider", None) not in _PROVIDERS_LEAVING_CACHE_OUT_OF_INPUT
    ):
        return input_tokens
    return input_tokens + (cached or 0)


def _first_present(*values: Any) -> Any:
    return next((value for value in values if value is not None), None)


def _extract_context_from_collector(collector: Any) -> dict[str, Any] | None:
    try:
        last_log = collector.last
        calls = getattr(last_log, "calls", []) or [] if last_log else []
        selected_call = next(
            (c for c in calls if getattr(c, "selected", False)),
            calls[0] if calls else None,
        )
        usage = getattr(collector, "usage", None)

        context: dict[str, Any] = {}

        if selected_call is not None:
            provider = getattr(selected_call, "provider", None)
            if provider:
                context["provider"] = provider

            model = _model_of(selected_call)
            if model:
                context["model"] = model

        call_usage = getattr(selected_call, "usage", None) if selected_call else None
        cached_input_tokens = _first_present(
            getattr(usage, "cached_input_tokens", None),
            getattr(call_usage, "cached_input_tokens", None),
        )
        baml_tokens = {
            "inputTokens": _baml_input_tokens(
                usage, selected_call, cached_input_tokens
            ),
            "outputTokens": getattr(usage, "output_tokens", None)
            or getattr(call_usage, "output_tokens", None),
            "cachedInputTokens": cached_input_tokens,
        }
        http_response = getattr(selected_call, "http_response", None)
        response = _body_or_none(
            getattr(http_response, "body", None)
        ) or _streamed_response(selected_call)
        reported_tokens = (
            provider_calls.gemini_token_usage(response)
            or provider_calls.anthropic_token_usage(response)
            or provider_calls.bedrock_token_usage(response)
            or openai_cache_write_tokens((response or {}).get("usage"))
        )
        for key in _TOKEN_USAGE_KEYS:
            value = _first_present(reported_tokens.get(key), baml_tokens.get(key))
            if value is not None:
                context[key] = value
        if _cache_writes_unread(response, selected_call, context):
            context["cacheWritesUnknown"] = True
        cost_usd = _reported_cost_of(selected_call)
        if cost_usd is not None:
            context["costUsd"] = cost_usd

        timing = getattr(last_log, "timing", None) if last_log else None
        duration_ms = getattr(timing, "duration_ms", None)
        if duration_ms is not None:
            context["durationMs"] = duration_ms

        return context if context else None
    except Exception:
        return None


class TraceLink(TypedDict, total=False):
    trace_id: str
    trace_function_key: str
    span_id: str


class SpanContext(TypedDict, total=False):
    """Context for tracking nested spans."""

    traceId: str
    spanId: str
    threadId: int
    contexts: list[ContextEntry]
    rootOnlyContexts: list[ContextEntry]
    surface: CaptureSurface
    enclosingTrace: TraceLink
    nestedTrace: TraceLink
    variantChain: VariantChain
    spanName: str
    traceFunctionKey: str
    rootTraceFunctionKey: str
    instrumentation: SpanInstrumentation
    declaredNode: bool
    isRoot: bool
    metadata: dict[str, str | int | float | bool]
    sandboxAccess: dict[str, Any]
    ownsTraceFunctionKey: bool
    sharedContent: SharedSpanContent
    returned: bool


class MixedTracingError(RuntimeError):
    """Opt-in tracing (``span``) and opt-out tracing (``trace`` / ``node``)
    met in one call stack."""


_SURFACE_OF: dict[str, CaptureSurface] = {
    "span": "opt-in",
    "trace": "opt-out",
    "node": "opt-out",
}
_MIX_REMEDY = {
    "span": (
        "Inside a @trace subtree, configure a function with @node instead; "
        "@span is deprecated."
    ),
    "trace": "Decorate the caller with @trace as well; @span is deprecated.",
    "node": (
        "@node only takes effect beneath @trace. Decorate the caller with "
        "@trace; @span is deprecated."
    ),
}


def _warn_max_depth_removed() -> None:
    warnings.warn(
        "trace(max_depth=...) no longer limits anything and is ignored: "
        "discovery has no depth limit. Bound a trace with "
        "max_captured_subtree_spans instead. max_depth will be removed in the "
        "next minor release.",
        DeprecationWarning,
        stacklevel=3,
    )


def _mixed_tracing_error(entered: str, enclosing: str) -> MixedTracingError:
    return MixedTracingError(
        "Opt-in and opt-out tracing can't be mixed: "
        f"@{entered} ({_SURFACE_OF[entered]}) was entered inside a "
        f"@{enclosing} call ({_SURFACE_OF[enclosing]}). {_MIX_REMEDY[entered]}"
    )


def _enclosing_surface() -> CaptureSurface | None:
    stack = _span_stack.get()
    if not stack:
        return None
    return stack[-1].get("surface")


class TraceState(TypedDict, total=False):
    """State for tracking trace-level data."""

    traceId: str
    sessionId: str
    name: str
    contexts: list[ContextEntry]
    startedAt: str
    endedAt: str
    experimentId: str
    inputSourceTraceId: str
    replayScenarioId: str
    replayAttempt: int
    dbSnapshotRef: DbSnapshotRef
    dropped: bool
    ingestionType: str
    traceFunctionKey: str


# Async-safe context variable for tracking nested spans
# Uses Python's contextvars which properly propagate through async/await chains
_span_stack: ContextVar[list[SpanContext]] = ContextVar(
    "bitfab_span_stack", default=None
)

_enclosing_trace_function_keys: ContextVar[tuple[str, ...]] = ContextVar(
    "bitfab_enclosing_trace_function_keys", default=()
)

# Global dict to track active trace states (trace_id -> TraceState)
_active_trace_states: dict[str, TraceState] = {}

_node_variant: ContextVar[tuple[Callable[..., Any], str | None] | None] = ContextVar(
    "bitfab_node_variant", default=None
)

_trace_root_wrappers: weakref.WeakSet[Callable[..., Any]] = weakref.WeakSet()
_node_wrapper_bodies: weakref.WeakKeyDictionary[
    Callable[..., Any], Callable[..., Any]
] = weakref.WeakKeyDictionary()


def _is_trace_root(fn: Callable[..., Any]) -> bool:
    return fn in _trace_root_wrappers


def _without_node_settings(fn: Callable[..., Any]) -> Callable[..., Any]:
    try:
        return _node_wrapper_bodies.get(fn, fn)
    except TypeError:
        return fn


def _missing_recording_error(
    trace_function_key: str,
    span_name: str,
    call_index: int,
    variant_chain: VariantChain,
    called_with: str = "",
    recorded_arguments: list[str] | None = None,
) -> MissingRecordingError:
    reason = (
        "no recorded call had the same arguments"
        if recorded_arguments
        else f"recorded occurrence {call_index + 1} is unavailable"
    )
    message = (
        "The mock strategy selected span "
        f"'{trace_function_key}:{span_name}' for mocking, but {reason}. "
        f"The real span was not executed.{called_with}"
    )
    if variant_chain:
        variants = ", ".join(
            f"variant '{variant}' of '{name}'" for name, variant in variant_chain
        )
        message += (
            f" The call ran beneath {variants}, and it only matches recordings "
            "beneath the same name and variant, so each variant must be computed "
            "from the call's arguments."
        )
    elif (_replay_context.get() or {}).get("mock_tree_has_variants"):
        message += (
            " The recording has variants but this call ran beneath none, so a "
            "node that stopped computing its variant, or computes a different "
            "one, no longer matches its recording. Compute each variant from "
            "the call's arguments."
        )
    return MissingRecordingError(message)


def _root_trace_function_key_of(payload: dict[str, Any]) -> str | None:
    captured = payload.get(ROOT_TRACE_FUNCTION_KEY_FIELD)
    trace_id = payload.get("traceId")
    own = payload.get("traceFunctionKey")
    return _resolve_root_trace_function_key(
        captured if isinstance(captured, str) else None,
        trace_id if isinstance(trace_id, str) else None,
        own if isinstance(own, str) else None,
    )


def _resolve_root_trace_function_key(
    captured: str | None, trace_id: str | None, own: str | None
) -> str | None:
    if captured is not None:
        return captured
    if trace_id is not None:
        trace_state = _active_trace_states.get(trace_id)
        root_key = trace_state.get("traceFunctionKey") if trace_state else None
        if isinstance(root_key, str):
            return root_key
    return own


def _get_span_stack() -> list[SpanContext]:
    """Get the current span stack from async context."""
    stack = _span_stack.get()
    if stack is None:
        stack = []
        _span_stack.set(stack)
    return stack


class ActiveSpanContext(TypedDict):
    trace_id: str
    span_id: str


def _active_span_context() -> ActiveSpanContext | None:
    stack = _get_span_stack()
    if not stack:
        return None
    current = stack[-1]
    session = subtree.current_session()
    if session is not None and session.trace_id == current["traceId"]:
        return {
            "trace_id": session.trace_id,
            "span_id": subtree.current_parent_span_id(session),
        }
    return {"trace_id": current["traceId"], "span_id": current["spanId"]}


def _active_trace_function_key() -> str | None:
    stack = _get_span_stack()
    return stack[-1].get("rootTraceFunctionKey") if stack else None


def _active_root_span_key() -> str | None:
    stack = _get_span_stack()
    if not stack or not stack[-1].get("isRoot", False):
        return None
    return stack[-1].get("rootTraceFunctionKey")


def _trace_root_span_context() -> SpanContext | None:
    stack = _get_span_stack()
    if not stack:
        return None
    trace_id = stack[-1]["traceId"]
    return next(
        (
            context
            for context in reversed(stack)
            if context.get("isRoot", False) and context["traceId"] == trace_id
        ),
        None,
    )


def _attach_to_trace_root(context: dict[str, Any]) -> None:
    root = _trace_root_span_context()
    if root is not None:
        CurrentSpan(root).add_context(context)


def _running_trace_function_keys(stack: list[SpanContext]) -> list[str]:
    keys: list[str] = []
    candidates = list(_enclosing_trace_function_keys.get())
    candidates.extend(context.get("traceFunctionKey", "") for context in stack)
    for key in candidates:
        if key and key not in keys:
            keys.append(key)
    return keys


class CurrentSpan:
    """Handle to the current active span, allowing context to be added."""

    def __init__(
        self, context: SpanContext, trace_function_keys: list[str] | None = None
    ) -> None:
        self._context = context
        self._trace_function_keys = (
            trace_function_keys
            if trace_function_keys is not None
            else _running_trace_function_keys([context])
        )

    @property
    def id(self) -> str:
        """The Bitfab ID for the current span."""
        return self._context["spanId"]

    @property
    def trace_id(self) -> str:
        """The trace ID for the current span."""
        return self._context["traceId"]

    @property
    def trace_function_keys(self) -> list[str]:
        """The keys of every trace function running at this point, outermost
        first, each listed once. A trace function called inside another one
        comes after it, so a cost recorded here can be counted toward each of
        them. Empty outside a trace.
        """
        return list(self._trace_function_keys)

    def add_context(self, context: dict[str, Any]) -> None:
        """Add a context entry to this span.

        Each call adds one entry (the entire context dict) to the contexts array.

        Args:
            context: Dict with key-value pairs to add as one context entry
        """
        try:
            if not isinstance(context, dict):
                return

            existing: list[ContextEntry] = self._context.get("contexts", [])
            # Push the entire context object as one entry
            self._context["contexts"] = [*existing, context]
        except Exception:
            # Silently ignore - never crash the host app
            pass

    def set_prompt(self, prompt: str) -> None:
        """Set the prompt for this span.

        The prompt is stored in span_data.prompt. Calling multiple times
        overwrites the previous value.

        Args:
            prompt: The prompt string to store
        """
        try:
            if not isinstance(prompt, str):
                return
            self._context["prompt"] = prompt
        except Exception:
            # Silently ignore - never crash the host app
            pass

    def set_metadata(self, metadata: dict[str, str | int | float | bool]) -> None:
        """Merge metadata into this span, with later values for a key winning.

        Use it to label what the span did, for example
        ``{"delivery": "blocked"}`` on a message that was drafted but never
        sent. Values must be strings, numbers, or booleans; keys are 1 to 40 of
        ``A-Z a-z 0-9 _ . : -``. Bitfab returns keys and values in the
        case they were sent on ``client.spans.list``, and narrows that list
        with its ``metadata`` filter, matched case-insensitively. Sent even when content capture is off, like trace
        metadata.

        Args:
            metadata: Key-value pairs to merge into the span's metadata
        """
        try:
            if not isinstance(metadata, dict):
                return
            self._context["metadata"] = {
                **self._context.get("metadata", {}),
                **metadata,
            }
        except Exception:
            pass


def _on_event_loop_thread() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


class CurrentTrace:
    """Handle to the current active trace, allowing trace-level context to be set."""

    def __init__(self, context: SpanContext) -> None:
        self._trace_id = context["traceId"]
        self._root_trace_function_key = context.get("rootTraceFunctionKey")

    @property
    def trace_function_key(self) -> str:
        """The key of the trace function the current trace is stored under,
        which is the one that started it.

        A ``@span`` or ``get_function`` call inside another trace function
        joins that trace, so it reports the outer key. A ``trace()`` root
        inside another root starts its own trace, so it reports its own key.
        Empty string outside a trace.
        """
        return (
            _resolve_root_trace_function_key(
                self._root_trace_function_key, self._trace_id, None
            )
            or ""
        )

    def _get_or_create_trace_state(self) -> TraceState:
        """Get existing trace state or create a new one."""
        trace_state = _active_trace_states.get(self._trace_id)
        if trace_state is None:
            trace_state = TraceState(
                traceId=self._trace_id,
                startedAt=now_iso_timestamp(),
            )
            _active_trace_states[self._trace_id] = trace_state
        return trace_state

    def set_session_id(self, session_id: str) -> None:
        """Set the session ID for this trace.

        Session ID is used to group traces from the same user session.
        This is stored as a database column.

        Args:
            session_id: The session ID to set
        """
        try:
            trace_state = self._get_or_create_trace_state()
            trace_state["sessionId"] = session_id
        except Exception:
            # Silently ignore - never crash the host app
            pass

    def set_name(self, name: str) -> None:
        """Set the name for this trace.

        The name is the title Bitfab shows for the trace and a field you can
        search and filter on. Use it for the case, ticket, or record the run
        is about. Stored as a database column. Unset, the trace is titled by
        its trace function key.

        Args:
            name: The name to set
        """
        if not isinstance(name, str) or not name:
            return
        try:
            trace_state = self._get_or_create_trace_state()
            trace_state["name"] = name
        except Exception:
            pass

    def set_metadata(self, metadata: dict[str, Any]) -> None:
        """Set metadata for this trace.

        Metadata is stored in the raw trace data. Subsequent calls merge with
        existing metadata, with later values taking precedence.

        Args:
            metadata: Dict of key-value pairs to store as trace metadata
        """
        try:
            if not isinstance(metadata, dict):
                return

            record_caller_trace_metadata(self._trace_id, metadata)
        except Exception:
            # Silently ignore - never crash the host app
            pass

    def add_context(self, context: dict[str, Any]) -> None:
        """Add a context entry to this trace.

        Each call adds one entry (the entire context dict) to the contexts array.

        Args:
            context: Dict with key-value pairs to add as one context entry
        """
        try:
            if not isinstance(context, dict):
                return

            trace_state = self._get_or_create_trace_state()
            existing: list[ContextEntry] = trace_state.get("contexts", [])
            # Push the entire context object as one entry
            trace_state["contexts"] = [*existing, context]
        except Exception:
            # Silently ignore - never crash the host app
            pass

    def record_sandbox_state(self, name: str, state: Any) -> None:
        """Record the state a sandbox starts from when this trace is run again.

        Stored on the trace's root span. A scenario run hands it to the sandbox
        named ``name`` as ``ctx.recorded_state`` in its ``start`` (and a
        sandbox with no ``start`` starts from it). The first recording per
        name in a trace is kept, so call it before the run changes that
        service.

        Args:
            name: The sandbox's name, such as ``"Payments"``.
            state: JSON: dicts, lists, strings, numbers, booleans and None.

        Raises:
            TypeError: When ``state`` is not JSON.
        """
        json.dumps(state)
        try:
            root = _trace_root_span_context()
            fixture = f"{SANDBOX_FIXTURE_PREFIX}{name}"
            if root is not None and not has_integration_fixture(root, fixture):
                CurrentSpan(root).add_context(
                    create_integration_fixture_context(fixture, state)
                )
        except Exception:
            pass

    def drop(self) -> None:
        """Drop this trace.

        Flags the current in-flight trace. Once flagged, spans that complete
        afterward are not uploaded at all, and when the trace completes the
        completion request carries a top-level dropped: true so the server
        scrubs any payloads that already raced out and marks it dropped.

        Never throws into caller code.
        """
        try:
            trace_state = self._get_or_create_trace_state()
            trace_state["dropped"] = True
        except Exception:
            # Silently ignore - never crash the host app
            pass


def _validate_trace_id(trace_id: str) -> None:
    """Validate a canonical Bitfab trace ID."""
    if not _is_uuid(trace_id):
        raise ValueError("trace_id must be a valid Bitfab trace ID")


def _validate_span_id(id: str) -> None:
    """Validate a canonical Bitfab span ID."""
    if not _is_uuid(id):
        raise ValueError("id must be a valid Bitfab span ID")


def _is_uuid(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return str(uuid.UUID(value)) == value.lower()
    except ValueError:
        return False


class DetachedTrace:
    """A detached handle to a previously-created trace, looked up by its
    canonical Bitfab ID.

    Unlike ``get_current_trace()``, this handle is not tied to async context
    propagation - each method sends to the server immediately. Useful for
    adding context to a trace from a different process, request, or thread
    than the one that created it.

    Methods are blocking, like ``get_trace_span()``: each returns once the
    server has applied the change and raises if the server rejected it. They
    write whether or not capture is on.

    Example::

        trace = client.get_trace(trace_id)
        trace.add_context({"refund_status": "approved"})
        trace.set_metadata({"region": "us-west"})
    """

    def __init__(self, client: Bitfab, trace_id: str) -> None:
        self._client = client
        self._trace_id = trace_id

    @property
    def trace_id(self) -> str:
        """The canonical Bitfab trace ID this handle resolves."""
        return self._trace_id

    def add_context(self, context: dict[str, Any]) -> None:
        """Append a context entry. Server-side appends to the contexts array;
        existing entries are preserved.

        No-op when context is not a dict. Raises if the server rejects the
        update.
        """
        if not isinstance(context, dict):
            return
        self._client.http_client.patch_trace(
            self._trace_id, {"appendContexts": [context]}
        )

    def set_metadata(self, metadata: dict[str, Any]) -> None:
        """Merge metadata into this trace. Server-side shallow-merges new
        keys into the existing metadata object; existing keys are preserved
        unless overwritten.

        No-op when metadata is not a dict. Raises if the server rejects the
        update.
        """
        if not isinstance(metadata, dict):
            return
        self._client.http_client.patch_trace(
            self._trace_id, {"mergeMetadata": metadata}
        )

    def set_session_id(self, session_id: str) -> None:
        """Set the sessionId for this trace. Replaces any existing sessionId.

        No-op when session_id is empty. Raises if the server rejects the
        update.
        """
        if not isinstance(session_id, str) or not session_id:
            return
        self._client.http_client.patch_trace(
            self._trace_id, {"setSessionId": session_id}
        )

    def set_name(self, name: str) -> None:
        """Set the name for this trace. Replaces any existing name.

        No-op when name is empty. Raises if the server rejects the update.
        """
        if not isinstance(name, str) or not name:
            return
        self._client.http_client.patch_trace(self._trace_id, {"setName": name})


class _NoOpCurrentSpan:
    """No-op span handle returned when outside a span context."""

    @property
    def id(self) -> str:
        """Return empty string when outside a span context."""
        return ""

    @property
    def trace_id(self) -> str:
        """Return empty string when outside a span context."""
        return ""

    @property
    def trace_function_keys(self) -> list[str]:
        """Return an empty list when outside a span context."""
        return []

    def add_context(self, context: dict[str, Any]) -> None:
        pass

    def set_prompt(self, prompt: str) -> None:
        pass

    def set_metadata(self, metadata: dict[str, str | int | float | bool]) -> None:
        pass


class _NoOpCurrentTrace:
    """No-op trace handle returned when outside a span context."""

    @property
    def trace_function_key(self) -> str:
        """Return empty string when outside a span context."""
        return ""

    def set_session_id(self, session_id: str) -> None:
        pass

    def set_name(self, name: str) -> None:
        pass

    def set_metadata(self, metadata: dict[str, Any]) -> None:
        pass

    def add_context(self, context: dict[str, Any]) -> None:
        pass

    def record_sandbox_state(self, name: str, state: Any) -> None:
        pass

    def drop(self) -> None:
        pass


_NO_OP_SPAN = _NoOpCurrentSpan()
_NO_OP_TRACE = _NoOpCurrentTrace()


def get_current_span() -> CurrentSpan | _NoOpCurrentSpan:
    """Get a handle to the current active span.

    Call this from inside a traced function (decorated with ``@span``) to get
    a span handle that allows setting metadata at runtime.

    Returns a no-op object if called outside of a span context (methods do nothing).
    """
    stack = _get_span_stack()
    if stack:
        return CurrentSpan(stack[-1], _running_trace_function_keys(stack))
    return _NO_OP_SPAN


def get_current_replay_branch() -> ReplayBranch | None:
    """Get the database branch the current scenario run is running against.

    Call this from inside a function being run with
    ``client.run_scenarios(db_branch=...)`` and point your database client at
    ``branch.database_url`` so the scenario run reads the data as it was at trace
    time::

        branch = get_current_replay_branch()
        url = branch.database_url if branch else os.environ["DATABASE_URL"]

    Returns ``None`` outside a scenario run, and for a run whose source trace
    carried no DB snapshot reference, so live request code takes the same path
    it always did.
    """
    ctx: dict[str, Any] | None = _replay_context.get()
    if not ctx:
        return None
    lease = ctx.get("db_branch_lease")
    if not lease:
        return None
    # Surface the Bitfab trace ID (what the customer sees in the dashboard),
    # not the external trace ID. Falling back to the external one keeps replays
    # from external sources working until that path is fully wired.
    trace_id = ctx.get("source_bitfab_trace_id") or ctx.get("input_source_trace_id")
    if not trace_id:
        return None
    return ReplayBranch(lease, trace_id, ctx)


def postgres_sandbox_url(*, env_key: str = "DATABASE_URL") -> str | None:
    """The connection string your database client should use right now.

    Inside a scenario run with the Postgres sandbox on
    (``sandboxes={"postgres": True}`` or ``db_branch``), this is the
    sandbox: a copy of your database as it stood when the original trace ran.
    Everywhere else, in production and in a scenario run without the sandbox, it is
    the environment variable named by ``env_key``::

        engine = create_engine(postgres_sandbox_url())

    Reading the sandbox's connection string records on the run's trace that
    your code used the sandbox.
    """
    note_database_env_key(env_key)
    branch = get_current_replay_branch()
    if branch is not None:
        return branch.database_url
    return os.environ.get(env_key)


def get_current_trace() -> CurrentTrace | _NoOpCurrentTrace:
    """Get a handle to the current active trace.

    Call this from inside a traced function (decorated with ``@span``) to get
    a trace handle that allows setting trace-level context at runtime.

    Returns a no-op object if called outside of a span context (methods do nothing).
    """
    stack = _get_span_stack()
    if stack:
        return CurrentTrace(stack[-1])
    return _NO_OP_TRACE


@contextlib.contextmanager
def _trace_root_scope(scope: tuple[list[SpanContext], tuple[str, ...]]) -> Any:
    stack, enclosing_keys = scope
    stack_token = _span_stack.set(stack)
    keys_token = _enclosing_trace_function_keys.set(enclosing_keys)
    try:
        yield
    finally:
        _enclosing_trace_function_keys.reset(keys_token)
        _span_stack.reset(stack_token)


def _run_with_span_stack(stack: list[SpanContext], fn: Callable[[], T]) -> T:
    """Run a function with a new span stack context."""
    token = _span_stack.set(stack)
    try:
        return fn()
    finally:
        _span_stack.reset(token)


def _run_finalize(
    finalize: Callable[[Any], Any], output: Any
) -> tuple[Any, str | None]:
    """Apply a sync ``finalize`` to a span output. Returns ``(recorded, error)``.

    ``finalize`` turns a non-serializable value (a live stream) into a
    serializable view for the span output. It never affects the caller's
    return value. A throwing ``finalize`` records an error instead of
    crashing the host; an async ``finalize`` on a sync span is an error
    (use an async function instead).
    """
    try:
        finalized = finalize(output)
        if inspect.isawaitable(finalized):
            if inspect.iscoroutine(finalized):
                finalized.close()
            return None, (
                "finalize failed: async finalize is not supported on a sync span; "
                "use an async function"
            )
        return finalized, None
    except StreamFinalizationError as e:
        return e.output, str(e)
    except Exception as e:  # never crash the host app
        return None, f"finalize failed: {e}"


async def _run_finalize_async(
    finalize: Callable[[Any], Any], output: Any
) -> tuple[Any, str | None]:
    """Async counterpart of :func:`_run_finalize`; awaits an async ``finalize``."""
    try:
        finalized = finalize(output)
        if inspect.isawaitable(finalized):
            finalized = await finalized
        return finalized, None
    except StreamFinalizationError as e:
        return e.output, str(e)
    except Exception as e:  # never crash the host app
        return None, f"finalize failed: {e}"


logger = logging.getLogger(__name__)


def _function_span_name(fn: Any) -> str | None:
    qualname = getattr(fn, "__qualname__", None) or getattr(fn, "__name__", None)
    if not qualname:
        return None
    return subtree.qualified_span_name(qualname)


class AllowedEnvVars(TypedDict, total=False):
    """Allowed environment variables for LLM providers.

    Only these keys are permitted when passing environment variables
    to the Bitfab client for local BAML execution.

    Attributes:
        OPENAI_API_KEY: OpenAI API key for GPT models
    """

    OPENAI_API_KEY: str


SpanOccurrence = Union[Literal["first", "last"], int]


class CapturedSpan(TypedDict):
    id: str
    traceId: str
    parentSpanId: str | None
    name: str | None
    type: str
    input: Any
    output: Any
    contexts: list[dict[str, Any]]
    prompt: str | None
    metadata: dict[str, Any]
    metrics: dict[str, Any] | None
    errors: Any
    startedAt: str | None
    endedAt: str | None


def _no_recorded_spans(_name: Any) -> list[Any]:
    return []


def _seed_sandbox_session(
    client: Any, sandboxes: list[Sandbox], started_at: str
) -> SandboxSession:
    def make_start_ctx(sandbox: Sandbox) -> SandboxStartCtx:
        return SandboxStartCtx(
            name=sandbox.name,
            original_trace_id=None,
            trace_started_at=started_at,
            attempt=0,
            recorded_state=None,
            load_recorded_spans=_no_recorded_spans,
        )

    return SandboxSession(
        sandboxes=sandboxes,
        client=client,
        make_start_ctx=make_start_ctx,
        trace_started_at=started_at,
        keep_start_states=True,
    )


_SEED_INSIDE_RUNNING_LOOP = (
    "seed_trace('{key}', ...) was called from inside a running event loop. It "
    "runs the function to completion on its own loop, so call it from "
    "synchronous code (a script or a management command), not from a coroutine."
)


def _event_loop_is_running() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


async def _await_seeded(value: Awaitable[Any], session: SandboxSession | None) -> Any:
    try:
        return await value
    finally:
        if session is not None:
            await session.end_item()


def _end_seeded_item(session: SandboxSession | None) -> None:
    if session is None or not session.has_work_at_item_end():
        return
    if not _event_loop_is_running():
        asyncio.run(session.end_item())
        return
    ending = threading.Thread(target=lambda: asyncio.run(session.end_item()))
    ending.start()
    ending.join()


class Bitfab:
    """Client for making provider-based API calls via BAML."""

    def __init__(
        self,
        api_key: ApiKeyInput | None = None,
        service_url: str | None = None,
        env_vars: AllowedEnvVars | None = None,
        capture_enabled: bool | None = None,
        baml_client: Any = None,
        strict: bool = False,
        trace_across_threads: bool | None = None,
        max_captured_subtree_spans: int | None = None,
        simulation_plan: bool = True,
        integrations: Mapping[str, bool | str] | None = None,
        enabled: bool | None = None,
        include_packages: Collection[str] | None = None,
        sandboxes: Mapping[str, SandboxSetting] | None = None,
    ):
        """Initialize the Bitfab client.

        Args:
            api_key: The API key for Bitfab API authentication. Resolved lazily,
                the first time a span needs it, not at construction. Accepts a
                string or a function returning the key (resolved at first use,
                so it survives env loaded after import). When omitted or empty,
                the SDK falls back to reading ``BITFAB_API_KEY`` from the
                environment at first use.
            service_url: The base URL for the Bitfab API (default: https://bitfab.ai)
            env_vars: Environment variables for LLM provider API keys (only OPENAI_API_KEY is supported)
            capture_enabled: Whether traced calls are captured. When False,
                decorated functions run without recording a span and nothing is
                sent, except inside a scenario run or the one call ``seed_trace``
                runs, which always record their trace. None (default): read
                ``BITFAB_CAPTURE_ENABLED`` (0 or 1) at first use, and capture
                when it is unset.
            baml_client: The generated BAML client instance (e.g., ``b`` from baml_client). Used by wrap_baml() when no explicit client is passed.
            strict: When True, the first traced call with no resolvable API key
                raises instead of disabling tracing quietly. Off by default so a
                missing key never crashes the host app; turn it on in standalone
                scripts where an untraced run is a failure you want surfaced.
            trace_across_threads: Nest spans from worker threads and thread
                pools under the trace that submitted the work, so mocking covers
                fire there (see ``bitfab/thread_propagation.py``).
                True: on. False: off. None (default): on only when
                ``BITFAB_TRACE_ACROSS_THREADS=1`` is set, otherwise off.
                Process-global once installed; a later False never uninstalls.
            max_captured_subtree_spans: Cap on discovered calls sent with their
                inputs and outputs, for every ``trace()`` that does not pass
                its own. None (default): read
                ``BITFAB_MAX_CAPTURED_SUBTREE_SPANS``, then use 500. Declared
                nodes, nested trace roots, framework integration spans, and
                spans the loaded sim plan turned capture off for do not count,
                so they keep recording past it. Spans sent without inputs and
                outputs only because the sim plan could not be read still
                count. Past it, further discovered calls with capture on record
                nothing. LLM calls (BAML, Jev, and the provider client calls
                ``trace()`` records) never count and keep recording past it, so
                the trace's token usage and cost stay complete.
            simulation_plan: Read the organization's sim plan and apply its
                content-capture decisions (default: True). The first read starts
                here, and a root span entered while it is in flight waits for it,
                for at most the read timeout, once per client. False behaves
                exactly like ``BITFAB_DISABLE_SIM_PLAN``: no read, no wait,
                nothing held back, nothing stripped.
            integrations: Which client libraries the SDK records calls from
                inside a trace, by name. Model clients (``openai``,
                ``openrouter``, ``anthropic``, ``gemini``) are on by default;
                False turns one off, so its calls run untouched, record no
                span, and a scenario run cannot mock them, and a model client no
                Bitfab client has on is never patched. ``gmail`` (Google's
                Python client) is off by default because mail is sensitive;
                True, or ``BITFAB_ENABLED_INTEGRATIONS=gmail``, records each
                Gmail API call as a span named for its method, which the Gmail
                sandbox builds its starting mailbox from during a scenario run. While it
                is off only by default, the first Gmail call inside a trace warns
                once with how to turn it on; turning it off by name silences
                that. ``github`` (calls to ``api.github.com`` through
                ``requests``) is off by default because repos hold private
                code; True records each call as a span named for its
                operation (``github.contents.get``) and records the GitHub
                snapshot (every branch and tag head) the first time a trace
                calls a repo. ``"test-read-whole-object"`` for ``github``
                records as True does, and the first time a traced run reads
                any part of a pull request it also reads the whole pull
                request and saves it, with the GitHub snapshot, as the
                trace's GitHub sandbox state; every scenario run of the trace starts
                from that state, so the GitHub sandbox's
                ``"test-read-whole-object"`` mode answers any read of it
                without reaching GitHub. It is a test mode and may change or
                be removed. Whatever this says, a Gmail or GitHub call made
                during a scenario run never reaches the service's live state: its
                sandbox answers it. None
                (default) or a name left out: off when
                ``BITFAB_DISABLED_INTEGRATIONS`` lists it, on when
                ``BITFAB_ENABLED_INTEGRATIONS`` lists it (both comma
                separated; off wins when both do); a name given here wins
                over both variables. Raises ValueError for a name the SDK
                does not know.
            enabled: Deprecated alias for ``capture_enabled``. Warns once.
            include_packages: Installed packages whose calls every
                ``trace()`` root records like first-party calls, by import
                name (``"stripe"``) or distribution name. A root's own
                ``include_packages`` adds to this list. Only the package's own
                code is recorded, not the packages it depends on. Raises
                ValueError for a Bitfab package and TypeError for a single
                string.
            sandboxes: The sandbox mode each outside service runs in during a scenario
                run, keyed by service (``"gmail"``, ``"github"``, ``"slack"``,
                ``"linear"``, ``"postgres"``). Setting a mode also turns that
                service's recording on and records only what the mode needs
                on the original run: ``{"gmail": "recorded"}`` records every
                Gmail call with Google's reply, while
                ``{"gmail": "read-real-write-fake"}`` records each call
                without its content plus the accounts the run used (address
                and which credential, never a token). Each value is a mode
                name; ``True`` for the mode the service runs in when left out
                (Gmail ``"recorded"``, GitHub and Slack
                ``"read-real-write-fake"``, Linear ``"test-read-whole-object"``,
                Postgres ``"neon-branch"``); ``False`` to record nothing for
                it (a scenario run still runs its sandbox; only the run's own
                ``False`` turns it off); a built sandbox such as
                ``slack_sandbox(token=...)``; or ``{"mode": ..., "record":
                "every-mode"}`` to record what every mode of the service
                needs, so a scenario run can pick any of them. It runs each
                service in the mode its own ``sandboxes`` names, else the
                mode the trace recorded, else this mode, else the service's
                default. Each trace notes the modes its recording
                supports, and a scenario run asking for another mode fails
                before it runs. None (default) or a service left out: read
                ``BITFAB_SANDBOXES`` (``gmail=recorded,slack=read-real-write-fake``)
                for it, and otherwise record only what ``integrations`` turns
                on and run in the built-in default. Raises ValueError for
                an unknown service or mode, and when ``integrations`` turns a
                service off that this sets a mode for.
        """
        if enabled is not None:
            warn_once(
                "deprecated-enabled-option",
                "Bitfab(enabled=...) is deprecated; pass capture_enabled=... instead.",
            )
            capture_enabled = (
                enabled if capture_enabled is None else capture_enabled and enabled
            )
        self._api_key_config = api_key
        # Cached only once a non-empty key is found, so an early resolve (before
        # env loaded) can't poison a later one.
        self._resolved_api_key: str | None = None
        self._api_key_warned = False
        self.service_url = service_url or DEFAULT_SERVICE_URL
        self.env_vars = env_vars or {}
        self._capture_enabled_in_code = capture_enabled
        self._capture_enabled_from_env: bool | None = None
        self._strict = strict
        client_sandboxes = resolve_client_sandboxes(
            sandboxes,
            [name for name, on in (integrations or {}).items() if on is False],
        )
        self._sandboxes = client_sandboxes.replay
        self._sandbox_recording_needs = client_sandboxes.recording_needs()
        self._sandbox_recording_note = client_sandboxes.note()
        (
            self._disabled_integrations,
            self._integrations_off_by_default,
        ) = resolve_integrations(integrations, client_sandboxes.recording)
        self._integration_modes = resolve_integration_modes(integrations)
        self._patched_integrations = (
            provider_calls.INTEGRATION_NAMES - self._disabled_integrations
        )
        self.baml_client = baml_client
        self._llm_auto_traced: dict[Any, Callable[..., Any]] = {}
        self._llm_auto_runs: dict[Any, Callable[..., Any]] = {}
        self._llm_auto_traced_lock = threading.RLock()
        # The key is NOT read here. HttpClient gets a callable so the key is
        # resolved at send time, after any in-script load_dotenv() has run.
        self.http_client = HttpClient(
            api_key=self._resolve_api_key,
            service_url=self.service_url,
        )
        self._simulation_plan = SimulationPlan(
            self.http_client,
            simulation_plan,
            self._discard_span_payload,
            self._can_read_simulation_plan,
        )
        self.http_client.span_sender = self._send_span_payload
        self.http_client.trace_sender = self._send_trace_payload
        self.http_client.release_held_spans = self._simulation_plan.release
        self.http_client.stop_simulation_plan = self._simulation_plan.stop
        self.datasets = DatasetsClient(self.http_client)
        self.categories = CategoriesClient(self.http_client)
        self.invariants = InvariantsClient(self.http_client)
        self.organization_members = OrganizationMembersClient(self.http_client)
        self.traces = TracesClient(self.http_client)
        self.assertions = AssertionsClient(self.http_client)
        self.properties = PropertiesClient(self.http_client)
        self.spans = SpansClient(self.http_client)
        self.verdicts = VerdictsClient(self.http_client)
        self.experiments = ExperimentsClient(self.http_client)
        self.sandbox_stores = SandboxStoresClient(self.http_client)
        # Overrides registered via register_mock_override(); applied to every
        # replay after any per-call mock_override (per-call wins). See replay().
        self._mock_overrides: list[MockOverride] = []
        self._max_captured_subtree_spans_in_code = max_captured_subtree_spans
        self._include_packages = subtree.library_names(include_packages)
        subtree.library_prefixes(self._include_packages)
        self._max_captured_subtree_spans_from_env: int | None = None
        self._max_captured_subtree_spans_env_read = False
        resolved_trace_across_threads = (
            trace_across_threads
            if trace_across_threads is not None
            else os.environ.get("BITFAB_TRACE_ACROSS_THREADS", "").strip().lower()
            in ("1", "true", "yes")
        )
        if resolved_trace_across_threads:
            install_thread_propagation()
        provider_calls.install_import_hook(self._patched_integrations)
        provider_calls.instrument_loaded_clients()
        service_calls.register_client(self)
        service_hooks.install_recorded(self._disabled_integrations)
        start_commit_ref_resolution()
        self._simulation_plan.refresh()

    def _send_span_payload(
        self, payload: dict[str, Any], submit: Callable[[dict[str, Any]], None]
    ) -> None:
        try:
            self._simulation_plan.send(
                payload, _root_trace_function_key_of(payload), submit
            )
        except Exception as error:
            warn_once(
                "span-dropped",
                f"a span was dropped because the send step failed: {error}",
            )

    def _discard_span_payload(self, payload: dict[str, Any]) -> bool:
        trace_id = payload.get("sourceTraceId")
        raw_span = payload.get("rawSpan")
        span_id = raw_span.get("id") if isinstance(raw_span, dict) else None
        if not isinstance(trace_id, str) or not isinstance(span_id, str):
            return False
        self.http_client.span_tree.drop(trace_id, span_id)
        return self.http_client.trace_completion.abort(trace_id, span_id)

    def _send_trace_payload(
        self, payload: dict[str, Any], submit: Callable[[dict[str, Any]], None]
    ) -> None:
        try:
            self._simulation_plan.send_trace(payload, submit)
        except Exception as error:
            warn_once(
                "trace-dropped",
                f"a trace was dropped because the send step failed: {error}",
            )

    def flush(self, timeout: float = 30.0) -> bool:
        """Wait for this client's traces to reach Bitfab, and keep it open.

        Sends what this client has recorded so far: spans held back while the
        sim plan loads, the sandbox state recorded with them, and every span
        and trace waiting to be exported. Call it before a short-lived
        process exits, or before reading a trace back. Unlike :meth:`close`,
        the client keeps recording afterwards. The module-level
        ``flush_traces()`` does the same for every client in the process.

        Args:
            timeout: Maximum total seconds to wait.

        Returns:
            True when everything recorded was delivered within the deadline,
            False when delivery failed or work was still running.
        """
        deadline = time.monotonic() + max(timeout, 0)
        released = self.http_client.release_spans_held_for_plan(timeout)
        saved = flush_recorded_states(max(0.0, deadline - time.monotonic()))
        sent = self.http_client.flush_transport(max(0.0, deadline - time.monotonic()))
        return released and saved and sent

    def close(self, timeout: float = 30.0) -> bool:
        """Flush and permanently close this client's tracing resources.

        Args:
            timeout: Maximum total seconds to wait.

        Returns:
            True when pending requests and transports closed within the deadline.
        """
        return self.http_client.close(timeout)

    def __enter__(self) -> Bitfab:
        """Return this client for use as a context manager."""
        return self

    def __exit__(self, _exc_type: Any, _exc: Any, _traceback: Any) -> None:
        """Close tracing resources when leaving a context manager."""
        self.close()

    def register_mock_override(
        self,
        match_or_override: Union[str, NodeMatcher, MockOverride, MockOverrideResolver],
        value: MockValue = _REGISTER_VALUE_UNSET,
    ) -> None:
        """Register a mock override applied to every later scenario run.

        A mock override injects a custom value into the spans its ``match``
        predicate selects during a scenario run (full replacement of that span's
        output), so downstream real code runs against the substituted value.
        The ``value`` is either a flat value injected directly, or a callable
        invoked with a :class:`~bitfab.mock_override.MockOverrideCtx`. See
        :class:`~bitfab.mock_override.MockOverride`.

        Supported forms:

        * object: ``register_mock_override(MockOverride(match, value))``
        * ordered: ``register_mock_override(match, value)``
        * keyed: ``register_mock_override(trace_function_key, override_or_resolver)``
        * global resolver: ``register_mock_override(resolver)``; route on
          ``ctx.node.trace_function_key`` and return ``NO_MOCK_OVERRIDE`` to
          decline the current span

        Registered overrides apply after any per-call ``mock_override`` passed
        to :meth:`run_scenarios` (per-call wins for the same span), and both take
        precedence over the base ``mock`` strategy. Registrations accumulate;
        call :meth:`clear_mock_overrides` to reset.
        """
        if isinstance(match_or_override, str):
            trace_function_key = match_or_override
            if isinstance(value, MockOverride):
                keyed_match = value.match
                self._mock_overrides.append(
                    MockOverride(
                        match=lambda node: (
                            node.trace_function_key == trace_function_key
                            and keyed_match(node)
                        ),
                        value=value.value,
                    )
                )
                return
            if callable(value):
                self._mock_overrides.append(
                    MockOverride(
                        match=lambda node: (
                            node.trace_function_key == trace_function_key
                        ),
                        value=value,
                    )
                )
                return
            raise ValueError(
                "register_mock_override(trace_function_key, override) requires "
                "a MockOverride or callable resolver."
            )
        if isinstance(match_or_override, MockOverride):
            if value is not _REGISTER_VALUE_UNSET:
                raise ValueError(
                    "register_mock_override takes either a MockOverride, or a "
                    "(match, value) pair, not both."
                )
            self._mock_overrides.append(match_or_override)
            return
        if value is _REGISTER_VALUE_UNSET and callable(match_or_override):
            self._mock_overrides.append(
                MockOverride(match=lambda _node: True, value=match_or_override)
            )
            return
        if value is _REGISTER_VALUE_UNSET:
            raise ValueError(
                "register_mock_override(match, value) requires a value as the "
                "second argument."
            )
        self._mock_overrides.append(MockOverride(match=match_or_override, value=value))

    def clear_mock_overrides(self) -> None:
        """Remove all overrides registered via :meth:`register_mock_override`."""
        self._mock_overrides = []

    def _resolve_api_key_without_raising(self) -> str | None:
        replay_key = os.environ.get(REPLAY_API_KEY_ENV)
        if replay_key and replay_key.strip():
            return replay_key
        if self._resolved_api_key is not None:
            return self._resolved_api_key
        from_config = (
            self._api_key_config()
            if callable(self._api_key_config)
            else self._api_key_config
        )
        candidate = (
            from_config
            if from_config and from_config.strip()
            else os.environ.get("BITFAB_API_KEY")
        )
        key = candidate if candidate and candidate.strip() else None
        if key:
            self._resolved_api_key = key
        return key

    def _resolve_api_key(self) -> str | None:
        """Resolve the API key lazily, the first time a span actually needs it.

        The key is intentionally NOT read at construction. A module that builds
        the client at import time (e.g. ``Bitfab(api_key=os.environ.get(...))``)
        runs before the entrypoint's ``load_dotenv()`` when imported early, so
        the key would be empty at construction even though it is set moments
        later. Resolving here (first decorated call / first request) reads it
        after env loading has run.

        Resolution order: the configured value (string, or function called
        while still unresolved), then a fallback read of ``BITFAB_API_KEY`` from
        the environment. Once a non-empty key is found it is cached.
        """
        key = self._resolve_api_key_without_raising()
        if key:
            return key
        if self._strict:
            raise RuntimeError(
                "Bitfab: no API key resolved. Set BITFAB_API_KEY or pass "
                "api_key to Bitfab(). If a script loads env with dotenv, load "
                "it before importing the module that constructs the client "
                "(e.g. `dotenv run -- python script.py`), or pass "
                "api_key=lambda: os.environ.get('BITFAB_API_KEY')."
            )
        if self._capture_configured() and not self._api_key_warned:
            self._api_key_warned = True
            logger.warning(
                "Bitfab: api_key is empty - tracing is disabled. "
                "Provide a valid API key to enable tracing."
            )
        return None

    def _awaits_first_simulation_plan_read(self) -> bool:
        try:
            if _get_span_stack() or subtree.current_session() is not None:
                return False
            self._simulation_plan.refresh()
            return self._simulation_plan.awaiting_first_read()
        except Exception:
            return False

    def _resolve_max_captured_subtree_spans(self, override: int | None) -> int:
        if override is not None:
            return override
        if self._max_captured_subtree_spans_in_code is not None:
            return self._max_captured_subtree_spans_in_code
        if not self._max_captured_subtree_spans_env_read:
            self._max_captured_subtree_spans_from_env = read_positive_int_env(
                MAX_CAPTURED_SUBTREE_SPANS_ENV
            )
            self._max_captured_subtree_spans_env_read = True
        if self._max_captured_subtree_spans_from_env is not None:
            return self._max_captured_subtree_spans_from_env
        return subtree.DEFAULT_MAX_CAPTURED_SUBTREE_SPANS

    def _capture_configured(self) -> bool:
        """The on/off intent behind capture: what the constructor was passed
        when it was passed one, otherwise ``BITFAB_CAPTURE_ENABLED``, otherwise
        on. Read at first use and cached, so a client built at import time
        still sees env a script loaded afterwards."""
        if self._capture_enabled_in_code is not None:
            return self._capture_enabled_in_code
        if self._capture_enabled_from_env is None:
            from_env = read_boolean_env(CAPTURE_ENABLED_ENV)
            self._capture_enabled_from_env = True if from_env is None else from_env
        return self._capture_enabled_from_env

    def _capture_configured_uncached(self) -> bool:
        if self._capture_enabled_in_code is not None:
            return self._capture_enabled_in_code
        if self._capture_enabled_from_env is not None:
            return self._capture_enabled_from_env
        from_env = read_boolean_env(CAPTURE_ENABLED_ENV)
        return True if from_env is None else from_env

    def _is_capture_enabled(self) -> bool:
        """Whether capture is on, decided lazily at call time (not frozen at
        construction). ``capture_enabled=False`` short-circuits without ever
        touching the key."""
        if not self._capture_configured():
            return False
        return self._resolve_api_key() is not None

    def _should_record(self) -> bool:
        """Whether a traced call records a span right now: capture is on, or
        the call runs inside a scenario run or a ``seed_trace`` call, which
        record regardless of the capture flag. Either way a key must resolve."""
        if (
            not self._capture_configured()
            and not _in_replay_item()
            and not _in_seed_scope()
        ):
            return False
        return self._resolve_api_key() is not None

    def _can_read_simulation_plan(self) -> bool:
        recording = (
            self._capture_configured_uncached() or _in_replay_item() or _in_seed_scope()
        )
        return recording and self._resolve_api_key_without_raising() is not None

    def _prepare_framework_integration(self) -> None:
        if self._capture_configured() and self._strict:
            self._resolve_api_key()

    @property
    def capture_enabled(self) -> bool:
        """Effective capture state, evaluated lazily: on only when not
        explicitly disabled AND an API key resolves. Reading this resolves the
        key (and may emit the one-time empty-key warning) exactly as the first
        traced call would. A scenario run always records, and ``seed_trace``
        records its one call, even when this is False."""
        return self._is_capture_enabled()

    @property
    def labels(self) -> VerdictsClient:
        """Deprecated alias for ``verdicts``. Use ``client.verdicts`` instead."""
        warn_once(
            "deprecated-labels-client",
            "Bitfab.labels is deprecated; use Bitfab.verdicts instead.",
        )
        return self.verdicts

    @property
    def enabled(self) -> bool:
        """Deprecated alias for ``capture_enabled``."""
        warn_once(
            "deprecated-enabled-property",
            "Bitfab.enabled is deprecated; read capture_enabled instead.",
        )
        return self._is_capture_enabled()

    @property
    def api_key(self) -> str | None:
        """The configured API key (the function form is resolved on read).
        Reflects what was passed to ``Bitfab(...)``; the ``BITFAB_API_KEY``
        environment fallback applied during actual tracing is not surfaced
        here, and reading this never warns."""
        return (
            self._api_key_config()
            if callable(self._api_key_config)
            else self._api_key_config
        )

    def _fetch_function_version(self, method_name: str) -> dict:
        """Fetch the function with its current version and BAML prompt from the server.

        Args:
            method_name: The name of the method to fetch

        Returns:
            Function version data including BAML prompt and providers

        Raises:
            ValueError: If function not found or has no prompt
        """
        result = self.http_client.lookup_function(method_name)

        # Check if function was not found
        if result.get("id") is None:
            raise ValueError(
                f'Function "{method_name}" not found. Create it at: {self.service_url}/functions'
            )

        # Check if function has no prompt
        if not result.get("prompt"):
            func_id = result.get("id")
            raise ValueError(
                f'Function "{method_name}" has no prompt configured. '
                f"Add one at: {self.service_url}/functions/{func_id}"
            )

        return result

    def call(self, method_name: str, **kwargs: Any) -> Any:
        """Call a method with the given named arguments via BAML execution.

        Args:
            method_name: The name of the method to call
            **kwargs: Named arguments to pass to the method

        Returns:
            The result of the BAML function execution

        Raises:
            ValueError: If no prompt is found or other API errors
        """
        try:
            function_version = self._fetch_function_version(method_name)
            execution_result = asyncio.run(
                run_function_with_baml(
                    function_version["prompt"],
                    kwargs,
                    function_version["providers"],
                    self.env_vars,
                )
            )

            # Create trace for the local execution
            # Serialize the result to JSON string
            if isinstance(execution_result.result, str):
                result_str = execution_result.result
            elif hasattr(execution_result.result, "model_dump"):
                result_str = json.dumps(execution_result.result.model_dump())
            elif hasattr(execution_result.result, "dict"):
                result_str = json.dumps(execution_result.result.dict())
            elif isinstance(execution_result.result, (dict, list)):
                result_str = json.dumps(execution_result.result)
            else:
                result_str = str(execution_result.result)

            # Create trace in background (fire-and-forget)
            trace_payload: dict[str, Any] = {
                "result": result_str,
                "source": "python-sdk",
            }
            if kwargs:
                trace_payload["inputs"] = kwargs
            if execution_result.raw_collector is not None:
                trace_payload["rawCollector"] = execution_result.raw_collector

            if self._should_record():
                self.http_client.send_internal_trace(
                    function_version["id"],
                    trace_payload,
                )

            return execution_result.result
        except Exception as e:
            logger.error(f"Error during local execution: {e}")
            raise

    def get_openai_tracing_processor(self):
        """Get a tracing processor for OpenAI Agents SDK integration.

        The processor implements the TracingProcessor interface from the OpenAI
        Agents SDK and can be registered to automatically capture traces and
        spans from agent execution.

        Example:
            ```python
            from bitfab import Bitfab
            from agents import add_trace_processor

            bitfab = Bitfab(api_key="your-api-key")
            processor = bitfab.get_openai_tracing_processor()

            # Add Bitfab without replacing other tracing processors.
            add_trace_processor(processor)
            ```

        Returns:
            A BitfabOpenAITracingProcessor instance configured for this client.
            Constructing it does not require openai-agents; only registering it
            with ``add_trace_processor`` does.

        See:
            https://openai.github.io/openai-agents-python/ref/tracing/
        """
        from bitfab.tracing import BitfabOpenAITracingProcessor

        self._prepare_framework_integration()
        return BitfabOpenAITracingProcessor(
            api_key="",
            service_url=self.service_url,
            get_active_span_context=_active_span_context,
            _http_client=self.http_client,
            _should_record=self._should_record,
        )

    def get_openai_agent_handler(self, trace_function_key: str):
        """Get an OpenAI Agents SDK handler that records a runnable root span.

        The processor from :meth:`get_openai_tracing_processor` captures
        everything inside a run (LLM calls, tools, handoffs) but never sees the
        caller's input, so a processor-only run records an empty-input root and
        is not runnable. This handler's ``wrap_run`` is a drop-in for
        ``Runner.run`` that opens a ``@bitfab.span`` root carrying the input and
        final output; the processor's spans nest beneath it. Register the
        processor once at startup, then call ``await handler.wrap_run(agent,
        input)`` in place of ``await Runner.run(agent, input)``.

        Example::

            from agents import Agent, Runner, add_trace_processor

            add_trace_processor(client.get_openai_tracing_processor())
            handler = client.get_openai_agent_handler("research-topic")
            result = await handler.wrap_run(agent, "Find X")

        Args:
            trace_function_key: Groups traces under this key in Bitfab

        Returns:
            A BitfabOpenAIAgentHandler instance configured for this client
        """
        from bitfab.openai_agent_sdk import BitfabOpenAIAgentHandler

        return BitfabOpenAIAgentHandler(
            client=self,
            trace_function_key=trace_function_key,
            get_active_span_context=_active_span_context,
        )

    def get_retell_integration(
        self,
        trace_function_key: str,
        *,
        retell_client: Any = None,
        mock_tools_on_replay: MockToolsOnReplay = False,
        trace_each_turn: bool = False,
    ):
        """Get experimental recording and running single turns again for Retell.ai voice agents.

        Retell runs a Retell LLM or conversation flow agent on its own
        servers, so a call is recorded once it ends:
        ``integration.record_call(call)`` records the call as one trace under
        this key with ``.call`` added, holding a span for each agent turn, and
        ``integration.run_call()`` returns the function that runs it. With
        ``trace_each_turn=True`` each turn is also a trace of its own under this
        key, and ``integration.run_turn(agent_version=...)`` returns the
        function that produces one recorded turn again through Retell's
        playground completion. This API may change before it is stable.

        Example::

            from retell import Retell

            retell = Retell(api_key=os.environ["RETELL_API_KEY"])
            integration = client.get_retell_integration(
                "retell-turn", retell_client=retell, trace_each_turn=True
            )
            integration.record_call(retell.call.retrieve(call_id))

            client.run_scenarios(
                "retell-turn",
                integration.run_turn(agent_version=12),
                code_change="skip",
            )

        Args:
            trace_function_key: Groups traces under this key in Bitfab
            retell_client: The ``retell.Retell`` or ``retell.AsyncRetell``
                client your scenario runs call. Omitted, one is built from
                ``RETELL_API_KEY`` on the first scenario run (``pip install
                'bitfab-py[retell]'``). Recording never calls Retell.
            mock_tools_on_replay: ``False`` (the default) lets every tool call
                during a scenario run reach the real tool, ``True`` answers them all
                with their recorded results without reaching it, and a list or
                tuple of tool names mocks only those tools. A mocked tool call
                with no recorded result fails the scenario run, except under
                ``"recorded-or-placeholder"``, which mocks every tool and
                answers such a call with a placeholder result
                (``{"status":"ok","mocked":true}``), never reaching the tool,
                naming it in the run trace's ``bitfab.unrecorded_tools``
                metadata, and marking its span with ``bitfab.placeholder``
                metadata.
                Under ``"recorded-or-live"`` such a call runs the tool live,
                real effects included, on every scenario run. The run's trace names
                those tools in its ``bitfab.live_tools`` metadata, and their
                spans carry ``bitfab.live_tool`` metadata. With ``mock="all"``
                nothing runs live, so such a call fails the item.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
                Retell answers mocked tools itself and can hold one next
                recorded result per tool at a time: one per reply, or one per
                call with ``simulated_caller=True``.
            trace_each_turn: Whether each turn of a recorded call is also a trace
                of its own. ``False`` (the default) records one trace for the
                call, with its turns as spans in it, so a turn cannot be
                run again on its own: run the call with ``run_call``.
                ``True`` records both, which ``run_turn`` needs.
        """
        from bitfab.retell import BitfabRetellIntegration

        self._prepare_framework_integration()
        return BitfabRetellIntegration(
            client=self,
            trace_function_key=trace_function_key,
            retell_client=retell_client,
            mock_tools_on_replay=mock_tools_on_replay,
            trace_each_turn=trace_each_turn,
        )

    def get_browserbase_integration(
        self,
        trace_function_key: str,
        *,
        browserbase_client: Any = None,
        mock_steps_on_replay: bool = False,
        trace_each_step: bool = False,
        redact: Callable[..., str] | None = None,
        metadata: Any = None,
        should_record: Callable[[Any], bool] | None = None,
        capture_bodies_from: Collection[str] | None = None,
        skip_bodies_from: Collection[str] = (),
        capture_timeout: float | None = None,
        request_body_key: str | bytes | None = None,
    ) -> BitfabBrowserbaseIntegration:
        """Get experimental recording and running single steps again for Browserbase.

        ``integration.instrument(page, session=session)`` traces what drives a
        Browserbase session: a Playwright page, a Stagehand session, or an MCP
        server connected to Browserbase's hosted MCP server. Each step records
        one runnable trace under this key, with the page it ran on and what
        the site answered kept on its root.
        ``integration.run_step(build_browser=...)`` is the scenario registry
        entry point that runs one recorded step again in a new Browserbase
        session that only sees the recorded web data. Requires ``websockets``
        (``pip install 'bitfab-py[browserbase]'``). This API may change before
        it is stable.

        Example::

            from browserbase import Browserbase

            browserbase = Browserbase()
            steps = client.get_browserbase_integration(
                "browser-step", browserbase_client=browserbase
            )
            session = browserbase.sessions.create()
            browser = playwright.chromium.connect_over_cdp(session.connect_url)
            page = steps.instrument(browser.contexts[0].pages[0], session=session)
            page.goto("https://example.com")

        Args:
            trace_function_key: Groups traces under this key in Bitfab
            browserbase_client: The ``browserbase.Browserbase`` or
                ``browserbase.AsyncBrowserbase`` client that looks up a session
                given by ID and creates the sessions scenario runs run in. Omitted,
                Bitfab calls Browserbase's API itself with
                ``BROWSERBASE_API_KEY``. Any object works that has a
                ``sessions`` attribute with these three methods, each sync or
                async (sync code needs sync ones):
                ``sessions.retrieve(session_id)`` returns the session with its
                ``connect_url`` (or ``connectUrl``), and is called only for a
                session given by ID;
                ``sessions.create(**settings)`` creates a session and returns
                it with its ``id`` (or ``session_id``) and, when it has one,
                ``connect_url``, called with ``browser_settings={"viewport":
                ...}`` during a scenario run; and
                ``sessions.update(session_id, status="REQUEST_RELEASE")`` ends
                it. A session may be an object or a dict.
            mock_steps_on_replay: ``False`` (the default) runs each step live,
                in a real browser session, when a function that takes browser
                steps is itself run again, such as your agent. ``True`` gives
                each step its recorded result without running it. Running
                one step with ``run_step`` always runs it.
            trace_each_step: Also saves each step as its own trace, so
                ``run_step`` can run it alone. A step that runs inside
                another trace, such as your agent's, is always recorded as a
                span there; with ``False`` (the default) that is its only
                record. Outside any trace, a step always creates one. Needs Python 3.12 or later; earlier
                versions always record it in the trace around it.
            redact: Called with each text a step records before it is sent: its
                arguments, result, and error, the page, and the site's
                responses and addresses. Returns the text to record. A scenario run
                runs the step with the redacted arguments. What your own spans
                around a step record does not pass through it. Passwords typed
                into password fields, cookies, request headers, and request
                bodies are never read from the browser. Part of it runs on the
                SDK's own browser thread, where ``get_current_trace()`` cannot
                tell which trace it works for, so a ``redact`` that takes a
                second argument is also given a ``BrowserbaseStepContext``
                naming the step, its session, the trace it was called from
                (``trace_id``), its own trace (``step_trace_id``), and the
                ``replay_context`` it was given. A scenario run of one step calls it
                with that run's trace and the recorded ``replay_context``.
            metadata: Metadata set on each step's own trace, as
                ``get_current_trace().set_metadata()`` would: a dict, or a
                function called with each step's ``BrowserbaseStepContext``
                that returns one. When a step joins another trace instead of
                starting its own, it is set on the step's span. A function
                that raises is skipped with a warning.
            should_record: Called with each step's
                ``BrowserbaseStepContext`` before the page is read. Return
                False to record the step without its page and the site's
                responses: the step still runs and its trace still has its
                arguments and result, but it cannot be run again on its own.
                Its span carries ``browserbase.capture_skipped`` metadata.
            capture_bodies_from: Domains whose response bodies are recorded,
                such as ``["example.com"]``, which also covers its subdomains.
                Omitted, every domain's are. Other responses are recorded with
                their address, status, and headers and marked
                ``bodySkipped``, their bodies never read from the browser. A
                scenario run refuses them and lists them in ``unrecordedRequests``.
            skip_bodies_from: Domains whose response bodies are never
                recorded, marked the same way. Takes precedence over
                ``capture_bodies_from``.
            capture_timeout: Most seconds a step waits for its page to be
                recorded, in all: for the recording connection, then for the
                page before and after the step. Omitted, a step waits up to 10
                seconds for the connection and 8 for each read. Set, it
                replaces those limits, shorter or longer, and the
                connection opens in the background, so a step that comes
                before it is ready runs at once, and the steps after it are
                recorded once it is. A step that runs out of time is recorded
                without its page, with ``browserbase.capture_skipped``
                metadata on its span saying why (``connecting`` or
                ``timeout``), and cannot be run again on its own.
            request_body_key: Optional, and most people don't need it. Each
                request body the page sends is passed through ``redact`` with
                its step's ``BrowserbaseStepContext`` and kept only as a hash,
                so a scenario run can tell which recorded answer to give it. Omitted,
                the hash is a plain SHA-256, and a scenario run matches by body with
                no setup. Someone who can read the trace could check a guess at
                a short body against it, but the same text is usually in the
                step's arguments, page, and responses too, which only
                ``redact`` protects. Given, the hash is keyed with this secret
                (HMAC-SHA256), so a body cannot be guessed from it; use the
                same key everywhere steps are recorded and run again. A scenario run
                of a step hashed with a key it does not have warns, ignores
                that step's hashes, answers requests to the same address in
                the order they were recorded, and sets
                ``browserbase.request_hash_ignored`` metadata on its trace.

        Raises:
            ImportError: If ``websockets`` is not installed
            ValueError: If ``capture_timeout`` is negative, a domain is not a
                domain name, or ``request_body_key`` is empty.
            TypeError: If ``metadata`` is neither a dict nor a function,
                ``capture_bodies_from`` or ``skip_bodies_from`` is one string,
                or ``request_body_key`` is neither a str nor bytes.
        """
        try:
            import websockets.asyncio.client  # noqa: F401
        except ImportError as err:
            raise ImportError(
                "The Browserbase integration requires websockets 13 or later. "
                "Install it with: pip install 'bitfab-py[browserbase]'"
            ) from err

        from bitfab.browserbase import BitfabBrowserbaseIntegration

        self._prepare_framework_integration()
        return BitfabBrowserbaseIntegration(
            client=self,
            trace_function_key=trace_function_key,
            browserbase_client=browserbase_client,
            mock_steps_on_replay=mock_steps_on_replay,
            trace_each_step=trace_each_step,
            redact=redact,
            metadata=metadata,
            should_record=should_record,
            capture_bodies_from=capture_bodies_from,
            skip_bodies_from=skip_bodies_from,
            capture_timeout=capture_timeout,
            request_body_key=request_body_key,
        )

    def get_langgraph_callback_handler(self, trace_function_key: str):
        """Get a LangGraph/LangChain callback handler for tracing.

        The handler implements LangChain's BaseCallbackHandler and captures
        graph node execution, LLM calls, and tool invocations as Bitfab spans.

        Example::

            from bitfab import Bitfab

            bitfab = Bitfab(api_key="your-api-key")
            handler = bitfab.get_langgraph_callback_handler("my-agent")

            result = agent.invoke(
                {"messages": [...]},
                config={"callbacks": [handler]},
            )

        Args:
            trace_function_key: Groups traces under this key in Bitfab

        Returns:
            A BitfabLangGraphCallbackHandler instance configured for this client

        Raises:
            ImportError: If langchain-core is not installed
        """
        from bitfab.langgraph import BitfabLangGraphCallbackHandler

        self._prepare_framework_integration()
        return BitfabLangGraphCallbackHandler(
            api_key="",
            trace_function_key=trace_function_key,
            service_url=self.service_url,
            get_active_span_context=_active_span_context,
            _http_client=self.http_client,
            _should_record=self._should_record,
        )

    def get_langchain_callback_handler(self, trace_function_key: str):
        """Get a LangChain callback handler for tracing.

        Alias of :meth:`get_langgraph_callback_handler`. LangChain chains and
        LangGraph graphs share the same callback system, so one handler
        serves both.

        Example::

            from bitfab import Bitfab

            bitfab = Bitfab(api_key="your-api-key")
            handler = bitfab.get_langchain_callback_handler("my-chain")

            result = chain.invoke(input, config={"callbacks": [handler]})

        Args:
            trace_function_key: Groups traces under this key in Bitfab

        Returns:
            A BitfabLangGraphCallbackHandler instance configured for this client

        Raises:
            ImportError: If langchain-core is not installed
        """
        return self.get_langgraph_callback_handler(trace_function_key)

    def get_langgraph_integration(
        self,
        trace_function_key: str,
        *,
        mock_tools_on_replay: MockToolsOnReplay = False,
    ) -> BitfabLangGraphIntegration:
        """Get experimental LangGraph callbacks and runnable tool calls.

        The returned integration combines native ``wrap_tool_call`` /
        ``awrap_tool_call`` hooks for a ``ToolNode``, a ``middleware`` for
        LangChain's ``create_agent`` and Deep Agents' ``create_deep_agent``
        (or the ``create_agent()`` / ``create_deep_agent()`` builders that add
        it), and ``instrument()`` for a callback-configured runnable graph
        entry point. Tool calls that do
        not pass through the hooks or the middleware are still recorded by the
        callback handler, but cannot be mocked during a scenario run. Lower-level
        callback and root wrappers remain available. This API may change before it is
        stable.

        Args:
            trace_function_key: Groups traces under this key in Bitfab
            mock_tools_on_replay: ``False`` (the default) runs every tool call
                live during a scenario run, ``True`` mocks every one that passes through
                the hooks or the middleware, and a list or tuple of tool names
                mocks only those tools. A mocked tool call the recorded run never made
                fails the scenario run, except under
                ``"recorded-or-placeholder"``, which mocks every tool and
                answers such a call with a placeholder result
                (``{"status":"ok","mocked":true}``), never running the tool,
                naming it in the run trace's ``bitfab.unrecorded_tools``
                metadata, and marking its span with ``bitfab.placeholder``
                metadata.
                Under ``"recorded-or-live"`` such a call runs the tool live,
                real effects included, on every scenario run. The run's trace names
                those tools in its ``bitfab.live_tools`` metadata, and their
                spans carry ``bitfab.live_tool`` metadata. With ``mock="all"``
                nothing runs live, so such a call fails the item.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
        """
        from bitfab.langgraph import BitfabLangGraphCallbackHandler
        from bitfab.langgraph_integration import BitfabLangGraphIntegration

        self._prepare_framework_integration()
        callback_handler = BitfabLangGraphCallbackHandler(
            api_key="",
            trace_function_key=trace_function_key,
            service_url=self.service_url,
            get_active_span_context=_active_span_context,
            _http_client=self.http_client,
            _should_record=self._should_record,
        )
        return BitfabLangGraphIntegration(
            client=self,
            trace_function_key=trace_function_key,
            callback_handler=callback_handler,
            mock_tools_on_replay=mock_tools_on_replay,
        )

    def get_livekit_integration(
        self,
        trace_function_key: str,
        *,
        mock_tools_on_replay: MockToolsOnReplay = False,
        call_trace_function_key: str | None = None,
        trace_each_turn: bool = False,
        redact: Callable[..., str] | None = None,
    ) -> BitfabLiveKitIntegration:
        """Get experimental tracing and running single turns again for LiveKit Agents.

        ``integration.instrument(session)`` traces an ``AgentSession``: each
        user turn records one runnable trace under this key, with the
        agent's LLM calls and tool calls beneath it and the conversation
        before the turn kept on its root. ``integration.run_turn(build_session=...,
        build_agent=...)`` is the scenario registry entry point that runs one
        recorded turn again through your own session and agent, and
        ``integration.run_call(...)`` is the one that runs a whole call from a
        LiveKit scenario with an LLM playing the other person. Turns recorded
        during a LiveKit simulation carry its run and scenario as trace
        metadata. Requires ``livekit-agents`` 1.6.10 or later
        (``pip install 'bitfab-py[livekit]'``).
        This API may change before it is stable.

        Args:
            trace_function_key: Groups traces under this key in Bitfab
            mock_tools_on_replay: ``False`` (the default) runs every tool call
                live during a scenario run, ``True`` returns their recorded results
                without running the tools, and a list or tuple of tool names mocks only
                those tools. A mocked tool call the recorded run never made fails
                the scenario run, except under
                ``"recorded-or-placeholder"``, which mocks every tool and
                answers such a call with a placeholder result
                (``{"status":"ok","mocked":true}``), never running the tool,
                naming it in the run trace's ``bitfab.unrecorded_tools``
                metadata, and marking its span with ``bitfab.placeholder``
                metadata.
                Under ``"recorded-or-live"`` such a call runs the tool live,
                real effects included, on every scenario run. The run's trace names
                those tools in its ``bitfab.live_tools`` metadata, and their
                spans carry ``bitfab.live_tool`` metadata. With ``mock="all"``
                nothing runs live, so such a call fails the item.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
                A LiveKit tool whose recorded result hands off to another agent
                always runs.
            call_trace_function_key: Also records each whole call as one trace
                under this key, from ``session.start`` until the session
                closes, holding each turn. Each turn is then a span of the
                call's trace, and also a trace of its own with ``trace_each_turn``.
                ``run_call`` records under this key when it is set
            trace_each_turn: Also saves each turn as its own trace, so
                ``run_turn`` can run it alone. A turn that runs inside
                another trace, yours or its whole call's, is always recorded
                as a span there; with ``False`` (the default) that is its only
                record. Outside any trace, a turn always creates one. A whole
                call is not affected: inside another trace it only adds spans.
                Needs Python 3.12 or later; earlier versions always record a
                turn only in the trace around it
            redact: Called with each piece of text before it is recorded,
                returning the text to record: what the caller and the agent
                say, the conversation sent to the LLM and its replies, tool
                arguments, results, and errors, the job's dispatch metadata,
                room name, and ``replay_userdata``, and the LiveKit scenario.
                It covers live recording, ``import_call``, and runs alike.
                Your agent, its LLM, and its tools still get the text as it
                was. Take a second argument to get a
                :class:`LiveKitRedactContext` naming where the text is from.
                Numbers, dict keys, and IDs are not passed to it. Text it
                raises on is recorded as ``"[redact failed]"``. Give the same
                text the same result every time, and leave text it already
                redacted as it is, since a scenario run starts from the redacted
                recording and matches its tool calls on their redacted
                arguments. What your own traced functions record is not
                passed to it

        Raises:
            ImportError: If ``livekit-agents`` is not installed
        """
        try:
            from bitfab.livekit_agents import BitfabLiveKitIntegration
        except ImportError as err:
            raise ImportError(
                "The LiveKit Agents integration requires livekit-agents 1.6.10 or "
                "later. Install it with: pip install 'bitfab-py[livekit]'"
            ) from err

        self._prepare_framework_integration()
        return BitfabLiveKitIntegration(
            client=self,
            trace_function_key=trace_function_key,
            mock_tools_on_replay=mock_tools_on_replay,
            call_trace_function_key=call_trace_function_key,
            trace_each_turn=trace_each_turn,
            redact=redact,
        )

    def get_deep_agents_integration(
        self,
        trace_function_key: str,
        *,
        mock_tools_on_replay: MockToolsOnReplay = False,
    ) -> BitfabLangGraphIntegration:
        """Get experimental tracing and scenario runs for LangChain Deep Agents.

        Alias of :meth:`get_langgraph_integration`, named for Deep Agents.
        Build the agent with ``integration.create_deep_agent(...)``, which
        takes Deep Agents' own arguments. Each run records one runnable root with
        the agent, its model calls, every subagent the ``task`` tool hands work
        to, and every tool call nested beneath them, including ``write_todos``
        and the built-in file tools. During a scenario run, the tool calls of the agent
        and its subagents, including ``task``, run live unless you mock them with
        ``mock_tools_on_replay``. A mocked ``task`` call does not re-run its
        subagent, and file changes recorded with a mocked file tool call are
        applied to the agent's files in that run.

        Args:
            trace_function_key: Groups traces under this key in Bitfab
            mock_tools_on_replay: ``False`` (the default) runs every tool call
                live during a scenario run, ``True`` mocks them all, and a list or tuple
                of tool names mocks only those tools. A mocked tool call the
                recorded run never made fails the scenario run, except under
                ``"recorded-or-placeholder"``, which mocks every tool and
                answers such a call with a placeholder result
                (``{"status":"ok","mocked":true}``), never running the tool,
                naming it in the run trace's ``bitfab.unrecorded_tools``
                metadata, and marking its span with ``bitfab.placeholder``
                metadata.
                Under ``"recorded-or-live"`` such a call runs the tool live,
                real effects included, on every scenario run. The run's trace names
                those tools in its ``bitfab.live_tools`` metadata, and their
                spans carry ``bitfab.live_tool`` metadata. With ``mock="all"``
                nothing runs live, so such a call fails the item.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.

        This API may change before it is stable.
        """
        return self.get_langgraph_integration(
            trace_function_key, mock_tools_on_replay=mock_tools_on_replay
        )

    def get_claude_agent_handler(self, trace_function_key: str):
        """Get a Claude Agent SDK handler for tracing.

        The handler captures LLM turns, tool invocations, and subagent
        execution as Bitfab spans with proper parent-child hierarchy.

        Example::

            from bitfab import Bitfab
            from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

            bitfab = Bitfab(api_key="your-api-key")
            handler = bitfab.get_claude_agent_handler("my-agent")

            options = handler.instrument_options(
                ClaudeAgentOptions(model="claude-sonnet-4-5-...")
            )

            async with ClaudeSDKClient(options=options) as client:
                await client.query("Do something")
                async for message in handler.wrap_response(client.receive_response()):
                    ...

        Args:
            trace_function_key: Groups traces under this key in Bitfab

        Returns:
            A BitfabClaudeAgentHandler instance configured for this client

        Raises:
            ImportError: If claude-agent-sdk is not installed
        """
        from bitfab.claude_agent_sdk import BitfabClaudeAgentHandler

        self._prepare_framework_integration()
        return BitfabClaudeAgentHandler(
            api_key="",
            trace_function_key=trace_function_key,
            service_url=self.service_url,
            get_active_span_context=_active_span_context,
            _http_client=self.http_client,
            _should_record=self._should_record,
        )

    def seed_trace(
        self,
        trace_function_key: str,
        fn: Callable,
        *,
        args: Sequence[Any] = (),
        kwargs: Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        session_id: str | None = None,
        name: str | None = None,
        sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None = None,
    ) -> str:
        """Run ``fn`` once and record the execution as an original trace.

        Capture stays off: this records exactly one call, with the same
        semantics capture-on would give it (root span, first-party subtree
        under the ``trace`` decorator's bounds, no mocking). The result is an
        original under ``trace_function_key``: ``run_scenarios`` selects it, and each
        scenario run of it links back as ``original_trace_id``. ``metadata`` is
        stored on the trace and handed to the run's ``adapt_inputs`` hook
        as ``ctx["metadata"]``.

        ``fn`` is resolved exactly as ``run_scenarios`` resolves it: a decorated
        function records under its own key (which must match), and a plain
        callable is wrapped under ``trace_function_key`` here. The recorded
        input is the real call and the output is what the run produced. An
        exception is recorded on the root span, the trace still persists, and
        the exception is re-raised.

        Call from synchronous code. An ``async def`` ``fn`` runs to completion
        on a fresh event loop; calling from inside a running loop raises.

        Args:
            trace_function_key: The key ``run_scenarios`` will select this trace by.
            fn: The function to run once.
            args: Positional arguments for the call.
            kwargs: Keyword arguments for the call.
            metadata: Stored on the trace and passed to ``adapt_inputs`` as
                ``ctx["metadata"]``. Put the case's provenance here.
            session_id: Optional session ID, to group related cases.
            name: The trace's title, and a field you can search and filter
                on. Put the case's own label here (a ticket id, a dataset row
                name) so the seeded trace is findable by it. Defaults to the
                trace function key.
            sandboxes: Sandboxes that answer the run's calls to their service
                instead of the real one, as they do in a scenario run: the Gmail,
                Slack, GitHub, Linear, Jira and Notion sandboxes, and
                sandboxes of your own. Takes a list, or settings keyed by
                service, such as ``{"slack": True, "gmail": False}``. A
                service left out uses the client's own ``sandboxes`` setting,
                and one the client does not name either reaches the real
                service. The postgres sandbox is refused, also when the client
                turns it on, since it needs the database branch only a scenario run
                leases: turn it off for the seed with ``{"postgres": False}``.
                Each sandbox starts from its
                ``start``, given a ``SandboxStartCtx`` whose ``trace_started_at`` is
                when this run started, and its starting state (taken even when the run
                never calls it) is saved as the trace's sandbox store, so
                every scenario run of the trace with that sandbox on starts from
                the same state. Writes the run makes stay in the sandbox and
                are not saved. ``sandbox_active`` is true for these sandboxes
                inside the run. A call the sandbox refuses raises after the
                trace is recorded, even when ``fn`` caught it.
                ``browserbase_sandbox(recording_trace_id=...)``
                serves the run's browser pages from the recording on that
                trace and links the new trace to it, so every scenario run serves
                them too. The linked trace is read before ``fn`` runs, and a
                missing one or one with no browser recording raises then.
                Without ``recording_trace_id`` the Browserbase sandbox serves
                nothing in a seed, and the browser uses the live web.

        Returns:
            The trace ID, usable with ``run_scenarios(trace_ids=[...])``.
        """
        return self._seed_trace(
            trace_function_key,
            fn,
            args=args,
            kwargs=kwargs,
            metadata=metadata,
            session_id=session_id,
            name=name,
            sandboxes=seed_sandboxes(sandboxes, self._sandboxes),
            trace_id=str(uuid.uuid4()),
        )

    def _seed_trace(
        self,
        trace_function_key: str,
        fn: Callable,
        *,
        args: Sequence[Any],
        kwargs: Mapping[str, Any] | None,
        metadata: Mapping[str, Any] | None,
        session_id: str | None,
        name: str | None,
        sandboxes: Sequence[Sandbox] | None,
        trace_id: str,
    ) -> str:
        chosen = list(sandboxes or [])
        target, _, _ = _resolve_replay_fn(self, fn, trace_function_key)
        call_args = tuple(args)
        call_kwargs = dict(kwargs or {})
        is_async = inspect.iscoroutinefunction(target) or inspect.iscoroutinefunction(
            inspect.unwrap(fn)
        )
        if is_async and _event_loop_is_running():
            raise RuntimeError(_SEED_INSIDE_RUNNING_LOOP.format(key=trace_function_key))
        if chosen:
            service_hooks.install_for_sandboxes(chosen)
            patch_points.check_sandboxes(
                (sandbox.name for sandbox in chosen), run="seed"
            )

        trace_state: TraceState = {
            "traceId": trace_id,
            "traceFunctionKey": trace_function_key,
            "startedAt": now_iso_timestamp(),
            "contexts": [],
            "ingestionType": "seeded",
        }
        if session_id is not None:
            trace_state["sessionId"] = session_id
        if name is not None:
            trace_state["name"] = name
        if metadata:
            record_caller_trace_metadata(trace_id, metadata)
        _active_trace_states[trace_id] = trace_state

        seed_ctx: dict[str, Any] = {"trace_id": trace_id}
        sandbox_session = None
        if chosen:
            sandbox_session = _seed_sandbox_session(
                self, chosen, trace_state["startedAt"]
            )
            seed_ctx[SANDBOX_SESSION_KEY] = sandbox_session
        token = _seed_context.set(seed_ctx)
        seeding = contextlib.ExitStack()
        seeding.enter_context(while_function_runs(seed_ctx))
        if sandbox_session is not None:
            seeding.enter_context(
                replay_item_running(sandbox_session.sandboxes, self, seed=True)
            )
        try:
            if sandbox_session is not None:
                sandbox_session.load_linked_recordings()
                sandbox_session.start_clock()
            result = target(*call_args, **call_kwargs)
            if inspect.isawaitable(result):
                if _event_loop_is_running():
                    if inspect.iscoroutine(result):
                        result.close()
                    raise RuntimeError(
                        _SEED_INSIDE_RUNNING_LOOP.format(key=trace_function_key)
                    )
                asyncio.run(_await_seeded(result, sandbox_session))
        finally:
            _end_seeded_item(sandbox_session)
            seeding.close()
            _seed_context.reset(token)
            google_calls.restore_replaced_tokens()
            unrecorded = _active_trace_states.pop(trace_id, None)
            flush_traces(timeout=30.0)
            retire_trace_metadata(trace_id)
            if sandbox_session is not None and unrecorded is None:
                write_sandbox_stores(
                    self.http_client, trace_id, sandbox_session.start_states()
                )
        if unrecorded is not None:
            raise RuntimeError(
                f"seed_trace recorded nothing for '{trace_function_key}': the call "
                "finished without a root span. Check that an API key resolves "
                "(BITFAB_API_KEY or api_key=), and that fn is a regular or async "
                "function rather than a generator."
            )
        failure = sandbox_session.failure() if sandbox_session else None
        if failure is not None:
            raise failure
        return trace_id

    def reseed_trace(
        self,
        trace_function_key: str,
        fn: Callable,
        *,
        trace_id: str,
        sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None = None,
    ) -> ReseedResult:
        source = self.http_client.get_reseed_source(trace_id)
        source_key = source.get("traceFunctionKey")
        if source_key != trace_function_key:
            raise ValueError(
                f"Trace {trace_id} belongs to '{source_key}', not '{trace_function_key}'."
            )
        _, _, auto_wrapped = _resolve_replay_fn(self, fn, trace_function_key)
        args, kwargs = _deserialize_inputs(
            {
                "input": source.get("input"),
                "inputMeta": source.get("inputMeta"),
                "inputSerialized": source.get("inputSerialized"),
            },
            dict_input_as_positional=auto_wrapped,
        )
        run_trace_id = self.seed_trace(
            trace_function_key,
            fn,
            args=args,
            kwargs=kwargs,
            metadata=source.get("metadata") or None,
            session_id=source.get("sessionId"),
            name=source.get("name"),
            sandboxes=sandboxes,
        )
        adopted = self.http_client.reseed_trace(trace_id, run_trace_id)
        return {
            "trace_id": adopted["traceId"],
            "previous_run_trace_id": adopted["previousRunTraceId"],
        }

    def seed_scenario(
        self,
        trace_function_key: str,
        *,
        description: str,
        name: str | None = None,
        args: Sequence[Any] | None = None,
        kwargs: Mapping[str, Any] | None = None,
        sandboxes: Mapping[str, Any] | None = None,
        sandbox_modes: Mapping[str, str | bool | None] | None = None,
        trigger: Any = None,
        data: Any = None,
        category_ids: Sequence[str] | None = None,
        external_id: str | None = None,
    ) -> str:
        """Save a scenario with no trace behind it, from a description alone or with an input.

        Nothing runs. With an input, it is recorded exactly as a traced call
        to the function would record it, and ``run_scenarios(scenario_ids=[...])``
        later calls the function with it. Without one, the scenario waits for
        an input to be written (by hand, or by Bitfab from the function's
        parameters) and is left out of runs until then. Use it for a case
        that never happened in production, where ``seed_trace`` would need a
        real run. A function nothing has traced yet is created, with one
        warning naming it so a mistyped key is noticed.

        Args:
            trace_function_key: The function the scenario runs through.
            description: Only the situation the run starts in, in a sentence
                or two. Never what the agent did or should do, and never the
                names of checks: what should happen goes in an
                invariant or an assertion. Required, and must not be blank.
            name: The scenario's title. Omitted lets Bitfab name it. Must not
                be blank when passed.
            args: Positional arguments for the call.
            kwargs: Keyword arguments for the call. Leaving out both ``args``
                and ``kwargs`` saves the scenario with no input yet. Earlier
                versions of the SDK read that as a call with no arguments,
                which is now written ``args=[]`` or ``kwargs={}``.
            sandboxes: The state each sandbox starts from when the scenario
                is run again, by sandbox name, in the shape that sandbox's
                ``start`` returns. It must be JSON. Omitted means sandboxes
                start as they would for any input.
            sandbox_modes: The sandboxes the scenario runs with, by sandbox
                name: a mode name, or ``True`` for the sandbox's default mode,
                such as ``{"Gmail": "recorded", "Slack": True}``. Every run
                of the scenario turns them on, with nothing passed by whoever
                starts it. A service named in the run's own ``sandboxes``
                uses that setting instead. A sandbox of your own takes only
                ``True``, and the run must still pass it. Omitted, a run
                uses the client's mode, then each sandbox's default. With an
                ``external_id`` already seeded, a sandbox left out keeps its
                saved mode and ``None`` takes one off.
            trigger: What sets the case off, stored on the scenario.
            data: Any further facts the case depends on, stored on the
                scenario.
            category_ids: Categories to file the scenario under.
            external_id: Your own stable name for the scenario, such as the
                ``id`` of a LiveKit scenario. Seeding again with the same
                ``external_id`` for the same function returns that scenario
                instead of adding another: unchanged when everything sent is
                the same, else updated in place, keeping its assertions,
                datasets, and runs. Omitted, every call adds a new scenario.
                Must not be blank when passed.

        Returns:
            The scenario ID, usable with ``run_scenarios(scenario_ids=[...])``.

        Raises:
            ValueError: When ``description`` is blank, ``name`` or
                ``external_id`` is passed blank, or the input is too large to
                record, before any request.
        """
        return self._seed_scenario(
            trace_function_key,
            description=description,
            name=name,
            args=args,
            kwargs=kwargs,
            sandboxes=sandboxes,
            sandbox_modes=sandbox_modes,
            trigger=trigger,
            data=data,
            category_ids=category_ids,
            external_id=external_id,
        )["id"]

    def update_scenario(
        self,
        scenario_id: str,
        *,
        archived: bool | None = None,
        sandbox_modes: Mapping[str, str | bool | None] | None = None,
    ) -> dict[str, Any]:
        """Change a scenario by id, and return its ``id``, ``name``,
        ``archivedAt``, and ``sandboxModes``.

        A scenario outside this organization raises ``requests.HTTPError``
        with a 404.

        Args:
            scenario_id: The scenario to change.
            archived: ``True`` keeps the scenario's traces and results but
                leaves it out of scenario lists and the review queue, and
                ``False`` unarchives it. Omitted leaves it as it is.
            sandbox_modes: The sandboxes the scenario runs with, by sandbox
                name, as :meth:`seed_scenario` takes them. A sandbox left out
                keeps its saved mode, and ``None`` takes one off, so the run
                goes back to the mode its trace recorded. Omitted changes
                none.

        Raises:
            ValueError: When there is nothing to change, before any request.
        """
        if archived is None and sandbox_modes is None:
            raise ValueError("update_scenario needs archived, sandbox_modes, or both.")
        body: dict[str, Any] = {}
        if archived is not None:
            body["archived"] = archived
        if sandbox_modes is not None:
            body["sandboxModes"] = dict(sandbox_modes)
        return self.http_client.request(
            f"/api/sdk/scenarios/{urllib.parse.quote(scenario_id, safe='')}",
            body,
            method="PATCH",
        )["scenario"]

    def _seed_scenario(
        self,
        trace_function_key: str,
        *,
        description: str,
        name: str | None = None,
        args: Sequence[Any] | None = None,
        kwargs: Mapping[str, Any] | None = None,
        sandboxes: Mapping[str, Any] | None = None,
        sandbox_modes: Mapping[str, str | bool | None] | None = None,
        trigger: Any = None,
        data: Any = None,
        category_ids: Sequence[str] | None = None,
        external_id: str | None = None,
    ) -> dict[str, str]:
        if not description.strip():
            raise ValueError("seed_scenario needs a description.")
        if name is not None and not name.strip():
            raise ValueError("seed_scenario needs a name when one is passed.")
        if external_id is not None and not external_id.strip():
            raise ValueError(
                "seed_scenario needs an external_id with text when one is passed."
            )
        body: dict[str, Any] = {
            "traceFunctionKey": trace_function_key,
            "description": description,
        }
        if name is not None:
            body["name"] = name
        if external_id is not None:
            body["externalId"] = external_id
        if args is not None or kwargs is not None:
            body.update(self._scenario_input(trace_function_key, args, kwargs))
        if sandboxes:
            body["sandboxes"] = dict(sandboxes)
        if sandbox_modes:
            body["sandboxModes"] = dict(sandbox_modes)
        if trigger is not None:
            body["trigger"] = trigger
        if data is not None:
            body["data"] = data
        if category_ids:
            body["categoryIds"] = list(category_ids)
        response = self.http_client.seed_scenario(body)
        if response.get("traceFunctionCreated") is True:
            warn_once(
                f"seed-scenario-created-function:{trace_function_key}",
                f"Bitfab had no trace function '{trace_function_key}', so seeding "
                "this scenario just created it. If the key is mistyped, seed the "
                "scenario again under the right key.",
            )
        return {
            "id": response["scenario"]["id"],
            "outcome": response.get("outcome") or "created",
        }

    def _scenario_input(
        self,
        trace_function_key: str,
        args: Sequence[Any] | None,
        kwargs: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        call_args = tuple(args or ())
        call_kwargs = dict(kwargs or {})
        readable, too_large, _ = self._readable_inputs(call_args, call_kwargs)
        if too_large or not isinstance(readable, list):
            raise ValueError(
                f"The input for '{trace_function_key}' is too large to record "
                f"({too_large_reason(_MAX_HUMAN_PAYLOAD_BYTES)}), so it cannot "
                "be saved as a scenario."
            )
        fields: dict[str, Any] = {"input": readable, "sdkLanguage": "python"}
        input_meta = self._input_meta(call_args, call_kwargs, readable).meta
        if input_meta is not None:
            fields["inputMeta"] = input_meta
        return fields

    def run_scenarios(
        self,
        fn_or_key: Union[Callable, str] | None = None,
        fn: Callable | None = None,
        *,
        limit: int | None = None,
        trace_ids: list[str] | None = None,
        scenario_ids: list[str] | None = None,
        name: str | None = None,
        notes: str | None = None,
        metadata: dict[str, str] | None = None,
        max_concurrency: int | _ConcurrencyUnset | None = _CONCURRENCY_UNSET,
        code_change: CodeChangeType | None = None,
        code_change_description: str | None = None,
        code_change_files: list[CodeChangeFile] | None = None,
        code_change_base: str | None = None,
        experiment_group_id: str | None = None,
        experiment_group_name: str | None = None,
        baseline_experiment_id: str | None = None,
        skip_experiment_group: bool = False,
        agent_session_id: str | None = None,
        dataset_id: str | None = None,
        dataset_ids: list[str] | None = None,
        only_with_assertions: bool = False,
        only_drafts: bool = False,
        category_ids: list[str] | None = None,
        skip_assertion_judging: bool = False,
        judge_assertions: bool | None = None,
        mock: MockStrategy = "marked",
        mock_override: Union[MockOverrideInput, list[MockOverrideInput]] | None = None,
        sandboxes: list[Sandbox] | Mapping[str, SandboxSetting] | None = None,
        sandbox_modes: Mapping[str, SandboxModeSetting] | None = None,
        experimental_selective_replay: SelectiveReplayOptions | None = None,
        adapt_inputs: Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None = None,
        db_branch: DbBranchOptions | bool | None = None,
        dry_run: bool = False,
        attempts: int | _ConcurrencyUnset = _CONCURRENCY_UNSET,
        concurrency: ReplayConcurrency | None = None,
        process_launcher: ProcessLauncher | None = None,
        on_item_start: Callable[[ReplayItemStartProgress], None] | None = None,
        on_item_finish: Callable[[ReplayItemFinishProgress], None] | None = None,
        on_progress: Callable[[ReplayProgress], None] | None = None,
        on_experiment_start: Callable[[ReplayExperimentStart], None] | None = None,
        resume: str | None = None,
        force: bool = False,
        retry_errored: bool = False,
        on_interrupt: Callable[[ReplayInterrupt], None] | None = None,
    ) -> ReplayResult:
        """Run scenarios through a function and create an experiment.

        Fetches the last N traces for the given trace function key (or the
        traces, scenarios, or datasets you select), re-runs each through the
        provided function (wrapped with span decorator for tracing), and
        returns comparison data.

        Deprecated: ``replay`` is the deprecated name of this same call. Use
        ``run_scenarios``, which takes the same arguments, returns the same
        result, and raises the same errors. ``replay`` keeps working and
        nothing warns at runtime.

        Two call forms:

        * ``client.run_scenarios(decorated_fn, ...)``: the trace function key
          is read from the ``@span`` decorator on the function.
        * ``client.run_scenarios("key", fn, ...)``: explicit key with any plain
          callable. Use this for handler-instrumented workflows
          (LangGraph/LangChain, Claude Agent SDK, OpenAI Agents), which record
          traces under a key with no decorated root function in the app. The
          SDK wraps ``fn`` in a span under the key internally, and a recorded
          dict root input (e.g. a LangGraph state) is passed as a single
          positional argument, matching the TypeScript SDK. (A decorated
          ``fn`` keeps decorated-path kwargs semantics even when a matching
          key is also passed.)

        Args:
            fn_or_key: The decorated function to run, or an explicit trace
                function key string (with the callable as the next argument).
            fn: The callable to run when ``fn_or_key`` is a key string.
            limit: Maximum number of traces to run (default: 5; maximum:
                5,000). Ignored when ``trace_ids`` or a dataset is passed
                because either source already determines how many traces
                run. Supplying ``trace_ids`` also emits a warning.
            trace_ids: Optional list of trace IDs to run (max 100)
            scenario_ids: Optional list of scenario IDs to run (max 100).
                A scenario runs its trace, or, when it was saved with an
                input of its own, calls ``fn`` with that input as positional
                arguments; a scenario with no trace behind it runs with
                ``mock="marked"`` or ``mock="none"`` only. Cannot be combined
                with ``trace_ids``, ``dataset_id`` or ``dataset_ids``.
                Scenarios this SDK cannot run are left out with a warning
                and listed on the result's ``skipped_scenarios``.
            name: What this run changes, in a few words, such as
                'baseline' or 'shorter system prompt'. Bitfab records the
                commit, branch, tree state, datasets, and who ran it with every
                experiment, so do not repeat them here.
            notes: Run conditions Bitfab cannot see on its own, such as an
                environment override or a forced feature flag. Kept on the
                experiment next to its name.
            metadata: Caller-owned tags on the experiment, such as which
                schedule launched it. Read back and filtered on through
                ``client.experiments``.
            max_concurrency: Maximum number of items to process in parallel.
                Set to 1 for sequential execution, or None for unlimited. Defaults to 10.
            code_change: Required. Which code change this run tests, stored
                on the resulting experiment so it can be reviewed alongside the
                results. A run without it is refused before any request is
                sent.

                - ``"working-tree"``: the uncommitted changes in the git
                  working tree, vs HEAD
                - ``"last-branch"``: the diff against the branch this one was
                  cut from, such as the branch below it in a stack, else the
                  default branch
                - ``"default-branch"``: the diff against where HEAD split from
                  the default branch (``origin/HEAD``, else ``origin/main``,
                  ``origin/master``, ``main``, ``master``)
                - ``"ref"``: the diff against where HEAD split from the branch
                  or commit in ``code_change_base``
                - ``"skip"``: no code change, such as for a baseline run
                - ``"manual"``: the files passed in ``code_change_files``

                The four git choices include uncommitted edits and untracked
                files, and warn and attach nothing when they find no changed
                files.
            code_change_description: Description of the code change being
                tested in this run. Defaults to one generated from the
                captured files. Not accepted with ``"skip"``.
            code_change_files: The edited files when ``code_change`` is
                ``"manual"``, and only then. Each entry is
                ``{"path", "before", "after"}``. Use ``""`` for newly created
                (``before``) or deleted (``after``) files.
            code_change_base: The branch or commit to diff against when
                ``code_change`` is ``"ref"``, and only then, such as ``"dev"``,
                ``"release/2.3"``, or a commit SHA. A branch that exists only on
                the remote is read as ``origin/<name>``. A name git cannot
                resolve is refused.
            experiment_group_id: UUID of the experiment group this run
                belongs to. An experiment group is one series of experiments
                testing one thing. Required, except for a dry run, a resume, or
                with ``skip_experiment_group``: reuse the ID of the group whose
                runs test the same thing, or pass a new UUID with
                ``experiment_group_name`` to start a group. A run without it
                is refused before any request is sent.
            experiment_group_name: Name for the experiment group, 1 to 120
                characters, named after what this run tests. Applied when this
                run creates the group or the group has no name yet. A group
                that already has a name keeps it. Requires
                ``experiment_group_id``.
            baseline_experiment_id: Optional UUID of an earlier experiment to
                compare this run against. The server refuses an experiment
                outside your organization. When omitted, the run is compared
                against the last matching experiment on the trace function's
                baseline branch, or against the original traces when there is
                none. Pass ``"original-traces"`` to always compare against the
                original traces.
            skip_experiment_group: Runs without an experiment group, for
                scripts and schedules whose runs should not be grouped. Cannot
                be combined with ``experiment_group_id`` or
                ``experiment_group_name``.
            agent_session_id: ID of the coding agent session that launched
                this run, 1 to 255 characters, stored on the experiment. When
                not given, the first non-empty of ``CLAUDE_CODE_SESSION_ID``,
                ``CODEX_THREAD_ID`` and ``AGENT_SESSION_ID`` is used.
            dataset_id: Optional UUID of the dataset this run is for.
                Mutually exclusive with ``dataset_ids``. Stored on the resulting
                experiment for durable dataset attribution; validated
                server-side against the org.
            dataset_ids: Optional dataset UUIDs this run is for, for
                benchmarking one function against several corpora in a single
                run. Mutually exclusive with ``dataset_id``. It runs the
                union of their traces and is attributed to every one of them.
            only_with_assertions: Run only the selected traces that carry at
                least one confirmed assertion. Narrows whatever ``limit``,
                ``trace_ids`` or ``dataset_ids`` chose, so a run that measures
                assertion outcomes doesn't pay to re-execute traces nothing can
                grade. With ``limit`` it selects the N most recent traces that
                HAVE confirmed assertions, rather than filtering the N most
                recent down to however few do. A draft assertion doesn't
                count, because a scenario run is only judged against assertions a
                person has confirmed.
            only_drafts: Run only the selected traces that carry at least
                one draft assertion: not confirmed, not rejected, and not
                archived. Narrows whatever ``limit``, ``trace_ids`` or
                ``dataset_ids`` chose, the way ``only_with_assertions`` does. With
                ``dataset_ids`` it runs the part of the dataset with a draft
                assertion, and the experiment shows as a subset of that
                dataset. A selection that narrows to nothing runs nothing.
            category_ids: Run only the selected traces that carry a
                confirmed assertion in one of these categories. Narrows a ``trace_ids`` or ``dataset_ids`` selection the way
                ``only_with_assertions`` does, but counts only assertions filed
                under a named category. It changes which traces run, not
                which assertions are judged on each scenario run. Passing it without
                ``trace_ids``, ``dataset_id`` or ``dataset_ids`` raises
                ``ValueError``. A selection that narrows to nothing runs
                nothing.
            skip_assertion_judging: Don't judge confirmed assertions on each
                run. Judging is on by default: every confirmed assertion is
                judged as its scenario run finishes and the verdict is saved as that
                assertion's agent verdict, and each judgement costs model calls.
            mock: Mock strategy for child spans during a scenario run.
                ``"marked"`` (default) only mocks child spans declared with
                ``mock_on_replay=True`` on ``@client.span(...)``; ``"none"``
                runs everything real; ``"all"`` returns every matched recorded
                child span's historical output. A selected occurrence that is unavailable
                errors the item without executing the real child.
            mock_override: Optional selective override(s) layered on top of
                ``mock``: a :class:`~bitfab.mock_override.MockOverride`, global
                resolver, or list. A resolver routes on
                ``ctx.node.trace_function_key`` and may return
                ``NO_MOCK_OVERRIDE`` to continue to lower-priority overrides
                and the base strategy. Per-call overrides are tried before any
                registered via
                :meth:`register_mock_override`, and fire even under
                ``mock="none"``. The root span is never overridden.
            sandboxes: Sandboxes that answer calls to outside services during
                each item, keeping state for the length of the item so a write
                followed by a read sees the write (see :class:`Sandbox`). A
                sandbox that matches a call answers it before any mock override
                or ``mock`` strategy. Either a dict keyed by service
                (``"gmail"``, ``"github"``, ``"slack"``, ``"linear"``,
                ``"postgres"``), taking the values ``Bitfab(sandboxes=...)``
                takes (a mode name, ``True``, ``False``, a built sandbox, or
                ``{"mode": ...}``), or a list of sandboxes, which is how a
                sandbox of your own is passed. A service named here runs as
                set here for this run; one left out runs in the client's
                ``sandboxes`` mode, then in its built-in default (the Gmail,
                GitHub and Linear sandboxes are on by default). A list entry
                with a built-in sandbox's name replaces it. A scenario run
                whose original trace recorded the service for other modes
                only fails before it runs, naming the mode to use instead.
            sandbox_modes: Deprecated alias for the dict form of
                ``sandboxes``; warns once. ``True`` for Gmail now runs
                ``"recorded"``. A service set here cannot also be set in
                ``sandboxes``.
            experimental_selective_replay: Opt-in must_run manifest. The
                server protects required subtrees and ancestors, combining them
                with each trace's assertions and recorded
                replay_reusable declarations. Requires mock="marked" without
                overrides and running in this process. Item selective_replay reports
                execution coverage, not assertion verdicts.
            adapt_inputs: Optional hook to reshape recorded inputs onto the
                current signature when the function's shape changed since the
                traces were captured. Receives ``(args, kwargs, AdaptContext)``
                and returns the ``(args, kwargs)`` passed to ``fn``.
            db_branch: Deprecated. Use the Postgres sandbox:
                ``sandboxes={"postgres": True}``, or
                ``sandboxes=[postgres_sandbox(min_cu=..., max_cu=...,
                warmup_sql=...)]`` to size and warm it. ``True`` and a
                :class:`DbBranchOptions` mapping still turn it on the same
                way, and ``False`` and omission still leave it off.
            attempts: How many times each source trace is run in this
                run (1 to 100, default 1). Superseded by ``concurrency``.
            concurrency: Optional :class:`ReplayConcurrency` carrying
                ``attempts``, ``max_concurrency`` and the ``primitive`` that
                runs them. Passing it alongside the ``attempts``/
                ``max_concurrency`` arguments is an error.
            on_item_finish: Optional callback invoked once per item as it
                finishes, always with that item and running totals (a
                :class:`ReplayItemFinishProgress`). It never receives a
                whole-run completion event. Use it to render the run's progress,
                for example a terminal progress bar. A raising callback never
                crashes the run.
            on_progress: Deprecated compatibility callback. It receives the
                same per-item events plus its legacy item-less terminal
                ``"complete"`` event. Ignored when ``on_item_finish`` is also
                provided.
            on_item_start: Optional callback invoked when a worker begins each
                item. Pair it with ``on_item_finish`` to distinguish queued work
                from in-flight work. A raising callback never crashes the run.
            on_experiment_start: Optional callback invoked once, as soon as the
                server has created the experiment and before any item runs,
                with its ``experiment_id`` and ``experiment_url``. Use it to
                show the experiment link even if the run later fails. A raising
                callback never crashes the run.
            resume: Experiment ID of the run to continue, one that stopped before every
                item finished. Runs only the traces and attempts that did not
                finish, in the same experiment, and returns the finished ones
                with ``carried_over=True`` and no payloads. Passing
                ``trace_ids``, ``scenario_ids``, ``limit``, ``dataset_id``,
                ``dataset_ids``, ``attempts``, ``only_with_assertions``,
                ``only_drafts``, ``category_ids`` or ``dry_run`` with it is
                an error, because the experiment already fixed them. Database
                branching and its settings also come from the experiment, so
                ``db_branch`` is ignored.
            force: Resume even when the experiment had activity in the last
                two minutes or its code change differs from the one it started
                with. Only valid with ``resume``.
            retry_errored: With ``resume``, also re-run the items that
                finished with an error, in the same experiment, replacing their
                errored results. Use it when items failed for a reason outside
                the code under test, such as a database that timed out. Without
                it, errored items are returned as carried-over errors. Only
                valid with ``resume``.
            on_interrupt: Optional callback invoked when SIGINT (Ctrl-C) or
                SIGTERM stops the run after the experiment started, once the
                experiment is marked interrupted. It receives
                ``experiment_id``, ``experiment_url`` and ``signal``
                (``"SIGINT"`` or ``"SIGTERM"``). When it is set, the SDK prints
                nothing itself. Without it, the SDK prints
                ``[replay] Experiment <id> interrupted.``. Either way the
                signal then goes on to any handler installed before the run,
                or ends the process as it normally would.

        Returns:
            ReplayResult with items (input, result, original_output, error),
            experiment_id, and experiment_url (``test_run_id`` and
            ``test_run_url`` are deprecated aliases carrying the same values)
        """
        if isinstance(fn_or_key, str):
            if fn is None:
                raise ValueError(
                    'run_scenarios("key", fn) requires a callable as the second argument.'
                )
            trace_function_key: str | None = fn_or_key
            replay_fn = fn
        elif fn_or_key is None:
            # Keyword-style legacy call: client.replay(fn=decorated_fn). The
            # first positional used to be named `fn`, so keep that spelling
            # working.
            if fn is None:
                raise ValueError(
                    "run_scenarios requires a function: run_scenarios(decorated_fn) or "
                    'run_scenarios("key", fn).'
                )
            trace_function_key = None
            replay_fn = fn
        else:
            if fn is not None:
                raise ValueError(
                    "Pass either run_scenarios(decorated_fn) or run_scenarios('key', fn), "
                    "not two callables."
                )
            trace_function_key = None
            replay_fn = fn_or_key
        return _run_replay(
            self,
            replay_fn,
            trace_function_key=trace_function_key,
            limit=limit,
            trace_ids=trace_ids,
            scenario_ids=scenario_ids,
            name=name,
            notes=notes,
            metadata=metadata,
            max_concurrency=max_concurrency,
            code_change=code_change,
            code_change_description=code_change_description,
            code_change_files=code_change_files,
            code_change_base=code_change_base,
            experiment_group_id=experiment_group_id,
            experiment_group_name=experiment_group_name,
            baseline_experiment_id=baseline_experiment_id,
            skip_experiment_group=skip_experiment_group,
            agent_session_id=agent_session_id,
            dataset_id=dataset_id,
            dataset_ids=dataset_ids,
            only_with_assertions=only_with_assertions,
            only_drafts=only_drafts,
            category_ids=category_ids,
            skip_assertion_judging=skip_assertion_judging,
            judge_assertions=judge_assertions,
            mock=mock,
            mock_override=mock_override,
            sandboxes=sandboxes,
            sandbox_modes=sandbox_modes,
            experimental_selective_replay=experimental_selective_replay,
            adapt_inputs=adapt_inputs,
            db_branch=db_branch,
            dry_run=dry_run,
            attempts=attempts,
            concurrency=concurrency,
            process_launcher=process_launcher,
            on_item_start=on_item_start,
            on_item_finish=on_item_finish,
            on_progress=on_progress,
            on_experiment_start=on_experiment_start,
            resume=resume,
            force=force,
            retry_errored=retry_errored,
            on_interrupt=on_interrupt,
        )

    replay = run_scenarios

    def span(
        self,
        trace_function_key: str,
        *,
        name: str | None = None,
        type: SpanType = "custom",
        capture_when: CaptureWhen = "always",
        test_run_id: str | None = None,
        mock_on_replay: bool = False,
        replay_reusable: bool = False,
        finalize: Callable[[Any], Any] | None = None,
        experiment_id: str | None = None,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        """Decorator to wrap a function and automatically create a span for its inputs and outputs.

        Deprecated: use :meth:`trace` to instrument a workflow, with
        :meth:`node` for a call that needs its own name, type, or mocking
        policy. ``span`` keeps working and nothing warns at runtime. On Python
        before 3.12, ``trace`` records only its root, so ``span`` is still the
        way to record nested calls there.

        The wrapped function behaves identically to the original, but sends
        span data to Bitfab in the background after each call. Nested spans
        are automatically tracked through async context propagation.

        ``span`` is the opt-in tracing surface: only the functions you
        decorate are recorded. :meth:`trace` and :meth:`node` are the opt-out
        surface, where everything beneath one root is recorded unless
        excluded. The two are never mixed in one call stack: a ``span`` call
        entered beneath an active ``trace`` raises :class:`MixedTracingError`.

        Example usage:
            ```python
            client = Bitfab(api_key="your-api-key")


            @client.span("order-processing")
            def process_order(order_id: str, items: list[str]) -> dict:
                # ... process order
                return {"total": 100}


            # With explicit span name and type
            @client.span("safety-check", name="ContentValidator", type="guardrail")
            def check_content(content: str) -> dict:
                return {"safe": True}


            # Async functions work too
            @client.span("fetch-data")
            async def fetch_data(url: str) -> dict:
                # ... fetch data
                return {"data": "result"}


            # Nested spans work automatically
            @client.span("outer-operation", type="agent")
            def outer():
                inner()  # This span will be a child of outer-operation


            @client.span("inner-operation", type="function")
            def inner():
                pass
            ```

        Args:
            trace_function_key: A string identifier for grouping spans (e.g., 'order-processing', 'user-auth')
            name: The name of the span. Defaults to the function name if available, otherwise the trace_function_key.
            type: The type of span. Defaults to "custom". Options: llm, agent, function, guardrail, handoff, custom
            capture_when: Controls whether the span may start a new trace. ``"always"``
                captures every call. ``"nested"`` captures only when another Bitfab
                span is active and otherwise runs the function untraced. Unknown
                values warn once and default to ``"always"``.
            test_run_id: Deprecated alias for ``experiment_id``.
            replay_reusable: Experimental output-only reuse of this entire subtree.
                Requires lossless JSON inputs/output, no hidden mutable reads,
                input mutation, identity dependence, or effects needed later.
                Declare when recording and when running scenarios; include all relevant
                changes in must_run. Ordinary scenario runs are unaffected. Not a safety
                mock.
            mock_on_replay: When True, a scenario run will reuse this span's historical
                output instead of executing the wrapped function under the default
                ``mock="marked"`` strategy; ignored outside a scenario run and under the
                ``mock="all"``/``mock="none"`` strategies.
                Use this for child spans that are expensive (paid LLM/API calls), slow, or
                non-deterministic - the root function still runs real code, only the marked
                descendants return their recorded output. A selected occurrence that is
                unavailable errors the item without executing the real child. Async-generator
                spans cannot be mocked; selecting one errors before iteration.
            finalize: Optional callable that records a serializable view of a
                non-serializable result (a live stream) as the span output, while the
                raw return value is handed back to the caller unchanged. Use it to trace
                streaming functions.

                What ``finalize`` receives depends on the wrapped function:

                - **async generator** (``async def ... yield``): the list of yielded
                    values (the streamed chunks), collected as they pass through to the
                    caller. This is non-destructive - the caller still receives every
                    chunk. Pass a prebuilt helper like ``finalizers.openai_chunks`` or
                    ``finalizers.anthropic_events`` to assemble ``{text, usage, ...}``.
                - **async / sync function**: the return value. finalize is applied
                    inline before the span is recorded - on an async span it is
                    awaited, so a live single-consumer stream returned here is blocked
                    on and consumed before the call returns. Prefer an async generator
                    for streaming; reserve this form for plain return values or results
                    with non-destructive accessors.

                The caller's return value is always the raw result, unchanged. On an
                async generator the recorded view is assembled in ``finally`` after
                iteration, so the caller has already received every chunk and nothing
                blocks. ``finalize`` may be async on an async (or async-generator) span;
                it must be sync on a sync span. If it raises, the span records an error
                instead of crashing the host.
            experiment_id: Optional experiment ID that attributes the span to an
                experiment.

        Returns:
            A decorator that wraps functions to create spans for inputs and outputs

        Raises:
            ValueError: If ``experiment_id`` and ``test_run_id`` are both passed
                with different values.
        """
        return self._span_impl(
            trace_function_key,
            name=name,
            type=type,
            capture_when=capture_when,
            experiment_id=resolve_experiment_id(
                experiment_id, test_run_id, where="Bitfab.span"
            ),
            mock_on_replay=mock_on_replay,
            replay_reusable=replay_reusable,
            finalize=finalize,
            surface="opt-in",
        )

    def _span_impl(
        self,
        trace_function_key: str,
        *,
        name: str | None = None,
        type: SpanType = "custom",
        capture_when: CaptureWhen = "always",
        experiment_id: str | None = None,
        mock_on_replay: bool = False,
        replay_reusable: bool = False,
        finalize: Callable[[Any], Any] | None = None,
        surface: CaptureSurface | None,
        mirror_in_enclosing_traces: bool = False,
        instrumentation: SpanInstrumentation | None = None,
        framework_parent_span_id: str | None = None,
        owns_llm_call: bool = False,
        owns_trace_function_key: bool = False,
        offers_root_to_integration: bool = False,
        placeholder_when_unrecorded: Callable[[], Any] | None = None,
        runs_when_unrecorded: bool = False,
        tool_fallback: ToolFallback | None = None,
        match_arguments: bool = False,
        waits_for_simulation_plan: bool = True,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        span_type = type
        explicit_name = name
        resolved_instrumentation = (
            instrumentation
            if instrumentation is not None
            else ("trace" if surface == "opt-out" else "span")
        )
        may_wait_for_simulation_plan = (
            waits_for_simulation_plan and capture_when != "nested"
        )
        self._simulation_plan.refresh()

        def decorator(fn: Callable[P, T]) -> Callable[P, T]:
            is_async = inspect.iscoroutinefunction(fn)
            is_async_gen = inspect.isasyncgenfunction(fn)
            is_sync_gen = inspect.isgeneratorfunction(fn)
            monitored_code = getattr(fn, "__code__", None)
            function_name = fn.__name__ or None
            # Span name priority: explicit name > qualified function name > trace_function_key
            span_name = explicit_name or _function_span_name(fn) or trace_function_key
            # `options` is kept lightweight and serializable: it is attached to
            # the wrapped function as `_bitfab_options` for introspection. The
            # wrappers close over `finalize` directly rather than reading it
            # here, so a callable never ends up on that attribute.
            options = {
                "name": explicit_name,
                "type": span_type,
                "capture_when": capture_when,
                "experiment_id": experiment_id,
                "mock_on_replay": mock_on_replay,
                "replay_reusable": replay_reusable,
            }

            # Detect if the decorated function is an instance/class method
            # so we can strip self/cls from the recorded span inputs
            try:
                sig = inspect.signature(fn)
                first_param = next(iter(sig.parameters), None)
                _is_method = first_param in ("self", "cls")
            except (ValueError, TypeError):
                _is_method = False

            def _build_span_context(
                args: tuple[Any, ...], kwargs: dict[str, Any]
            ) -> tuple[list[SpanContext], dict[str, Any], bool] | None:
                """Build span context and base params for tracing.

                Returns:
                    Tuple of (new_stack, base_params, is_root_span)
                """
                pending_variant = _node_variant.get()
                variant = None
                if pending_variant is not None:
                    _node_variant.set(None)
                    if pending_variant[0] is fn:
                        variant = pending_variant[1]
                resolved_capture_when: CaptureWhen = "always"
                if capture_when in ("always", "nested"):
                    resolved_capture_when = capture_when
                else:
                    warn_once(
                        f"invalid-capture-when:{trace_function_key}",
                        f"unknown capture_when value {capture_when!r}; defaulting to "
                        '"always". Valid values: "always", "nested".',
                    )

                current_stack = _get_span_stack()
                parent_context = current_stack[-1] if current_stack else None
                if (
                    surface == "opt-in"
                    and parent_context is not None
                    and parent_context.get("surface") == "opt-out"
                ):
                    raise _mixed_tracing_error("span", "trace")
                if resolved_capture_when == "nested" and parent_context is None:
                    return None

                enclosing_session = (
                    subtree.current_session()
                    if surface == "opt-out" and parent_context is None
                    else None
                )
                replay_ctx = _replay_context.get()
                seed_ctx = _seed_context.get()
                if parent_context:
                    trace_id = parent_context["traceId"]
                elif enclosing_session is not None:
                    trace_id = str(uuid.uuid4())
                else:
                    trace_id = (
                        (replay_ctx.get("trace_id") if replay_ctx else None)
                        or (seed_ctx.get("trace_id") if seed_ctx else None)
                        or stable_trace_id()
                        or str(uuid.uuid4())
                    )
                span_id = next_stable_span_id(trace_id) or str(uuid.uuid4())
                parent_span_id = (
                    (framework_parent_span_id or parent_context["spanId"])
                    if parent_context
                    else None
                )
                is_root_span = parent_span_id is None
                if is_root_span:
                    variant = None
                variant_chain = extend_variant_chain(
                    parent_context.get("variantChain", ()) if parent_context else (),
                    span_name,
                    variant,
                )

                executing_thread = threading.current_thread()
                runtime: dict[str, Any] = {
                    "thread_id": executing_thread.ident,
                    "thread_name": executing_thread.name,
                }
                if parent_context is not None:
                    parent_thread_id = parent_context.get("threadId")
                    if parent_thread_id is not None:
                        runtime["parent_thread_id"] = parent_thread_id
                submit_origin = _submit_origin.get()
                if submit_origin is not None:
                    runtime["submit_thread_id"] = submit_origin["thread_id"]
                    runtime["submit_thread_name"] = submit_origin["thread_name"]

                root_state_at_open = _active_trace_states.get(trace_id)
                new_context: SpanContext = {
                    "traceId": trace_id,
                    "spanId": span_id,
                    "threadId": executing_thread.ident or 0,
                    "spanName": span_name,
                    "traceFunctionKey": trace_function_key,
                    "rootTraceFunctionKey": (
                        root_state_at_open.get("traceFunctionKey", trace_function_key)
                        if root_state_at_open
                        else trace_function_key
                    ),
                    "instrumentation": resolved_instrumentation,
                    "declaredNode": mirror_in_enclosing_traces,
                    "isRoot": is_root_span,
                }
                if owns_trace_function_key:
                    new_context["ownsTraceFunctionKey"] = True
                if mirror_in_enclosing_traces:
                    new_context["sharedContent"] = SharedSpanContent()
                if (
                    is_root_span
                    and replay_ctx is None
                    and seed_ctx is None
                    and self._sandbox_recording_note
                ):
                    new_context["contexts"] = [
                        {
                            SANDBOX_RECORDING_CONTEXT_KEY: copy.deepcopy(
                                self._sandbox_recording_note
                            )
                        }
                    ]
                sandbox_session = current_session() if is_root_span else None
                clock_report = sandbox_session and sandbox_session.clock_report()
                if clock_report:
                    new_context.setdefault("contexts", []).append(clock_report)
                if surface is not None:
                    new_context["surface"] = surface
                if variant_chain:
                    new_context["variantChain"] = variant_chain
                if enclosing_session is not None:
                    new_context["enclosingTrace"] = {
                        "trace_id": enclosing_session.trace_id,
                        "trace_function_key": enclosing_session.label,
                    }
                nearest_captured_ancestor_span_id = (
                    self._nearest_captured_ancestor_span_id(current_stack)
                )
                new_stack = [*current_stack, new_context]
                resolved_experiment_id = (
                    replay_ctx["experiment_id"] if replay_ctx else experiment_id
                )
                input_source_span_id = (
                    replay_ctx.get("input_source_span_id") if replay_ctx else None
                )
                input_source_trace_id = (
                    replay_ctx.get("input_source_trace_id") if replay_ctx else None
                )
                replay_attempt = (
                    replay_ctx.get("replay_attempt") if replay_ctx else None
                )
                replay_scenario_id = (
                    replay_ctx.get("replay_scenario_id") if replay_ctx else None
                )

                started_at = now_iso_timestamp()
                if is_root_span:
                    self._simulation_plan.refresh()
                if is_root_span and trace_id not in _active_trace_states:
                    new_state = TraceState(
                        traceId=trace_id,
                        traceFunctionKey=trace_function_key,
                        startedAt=started_at,
                        dbSnapshotRef=build_snapshot_ref(started_at),
                    )
                    if resolved_experiment_id is not None:
                        new_state["experimentId"] = resolved_experiment_id
                    if input_source_trace_id is not None:
                        new_state["inputSourceTraceId"] = input_source_trace_id
                    if replay_attempt is not None:
                        new_state["replayAttempt"] = replay_attempt
                    if replay_scenario_id is not None:
                        new_state["replayScenarioId"] = replay_scenario_id
                    _active_trace_states[trace_id] = new_state

                # Strip self/cls from recorded args for methods
                recorded_args = args[1:] if _is_method and args else args

                root_state = _active_trace_states.get(trace_id)
                root_trace_function_key = (
                    root_state.get("traceFunctionKey", trace_function_key)
                    if root_state
                    else trace_function_key
                )

                base_params = {
                    "trace_function_key": trace_function_key,
                    "root_trace_function_key": root_trace_function_key,
                    "trace_id": trace_id,
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "nearest_captured_ancestor_span_id": nearest_captured_ancestor_span_id,
                    "raw_args": recorded_args,
                    "raw_kwargs": kwargs,
                    "started_at": started_at,
                    "function_name": function_name,
                    "span_name": span_name,
                    "span_type": span_type,
                    "experiment_id": resolved_experiment_id,
                    "input_source_span_id": input_source_span_id,
                    "is_root_span": is_root_span,
                    "runtime": runtime,
                    "instrumentation": resolved_instrumentation,
                    "variant": variant,
                    "replay_reusable": replay_reusable,
                    "replay_json_safe": (replay_reusable or mock_on_replay)
                    and finalize is None
                    and not is_async_gen
                    and not inspect.isgeneratorfunction(fn),
                }

                if offers_root_to_integration and is_root_span:
                    offer_replay_root(span_id, base_params)
                elif parent_span_id is not None:
                    claim_replay_root(parent_span_id, resolved_instrumentation)
                self.http_client.trace_completion.start(trace_id, span_id)
                return new_stack, base_params, is_root_span

            def _get_ended_at() -> str:
                return now_iso_timestamp()

            def _safe_send_span(span_context: SpanContext, **send_kwargs: Any) -> None:
                try:
                    runtime_contexts: list[ContextEntry] = [
                        *span_context.get("contexts", []),
                        *span_context.get("rootOnlyContexts", []),
                    ]
                    if runtime_contexts:
                        send_kwargs["contexts"] = runtime_contexts
                    runtime_prompt: str | None = span_context.get("prompt")
                    if runtime_prompt is not None:
                        send_kwargs["prompt"] = runtime_prompt
                    runtime_metadata = span_context.get("metadata")
                    if runtime_metadata is not None:
                        send_kwargs["metadata"] = runtime_metadata
                    enclosing_trace = span_context.get("enclosingTrace")
                    if enclosing_trace is not None:
                        send_kwargs["enclosing_trace"] = enclosing_trace
                    nested_trace = span_context.get("nestedTrace")
                    if nested_trace is not None:
                        send_kwargs["nested_trace"] = nested_trace
                    sandbox_access = span_context.get("sandboxAccess")
                    if sandbox_access is not None:
                        send_kwargs["sandbox_access"] = sandbox_access
                    shared_content = span_context.pop("sharedContent", None)
                    if shared_content is not None:
                        send_kwargs["shared_content"] = shared_content
                    self._send_span(
                        **send_kwargs, declared_node=mirror_in_enclosing_traces
                    )
                except Exception as error:
                    span_name = send_kwargs.get("span_name") or send_kwargs.get(
                        "trace_function_key"
                    )
                    warn_once(
                        f"span-send-failed:{span_name}",
                        f"span '{span_name}' was not sent ({_safe_type_name(error)}: {error}); its child spans will appear without a parent",
                    )
                finally:
                    span_context["returned"] = True
                    self.http_client.trace_completion.end(
                        span_context["traceId"], span_context["spanId"]
                    )

            def _end_when_stream_ends(
                recording: provider_calls.StreamRecording,
                span_context: SpanContext,
                borrowed: subtree.BorrowedSpan,
                base_params: dict[str, Any],
            ) -> None:
                def end(outcome: provider_calls.StreamOutcome) -> None:
                    span = CurrentSpan(span_context)
                    if outcome.prompt:
                        span.set_prompt(outcome.prompt)
                    for context in outcome.contexts or ():
                        span.add_context(context)
                    borrowed.emit(outcome.result, outcome.error)
                    _safe_send_span(
                        span_context,
                        **base_params,
                        result=outcome.result,
                        error=outcome.error,
                        ended_at=_get_ended_at(),
                    )

                recording.when_done(end)

            def call_in_enclosing_traces(
                call_args: tuple[Any, ...], call_kwargs: dict[str, Any]
            ) -> dict[str, Any]:
                if match_arguments and len(call_args) == 1 and not call_kwargs:
                    (sent,) = call_args
                    if isinstance(sent, dict):
                        return {"args": (), "kwargs": sent}
                return {"args": call_args, "kwargs": call_kwargs}

            def _resolve_recorded_output(
                mock_entry: dict[str, Any],
                fetch_span_output: Callable[[str], Any] | None,
            ) -> Any:
                """Resolve a mock tree entry's ORIGINAL recorded output.

                Prefer an inline output when the (eager) tree carried one
                (``mock="all"``, or an older server that returns outputs
                regardless of ``includeOutputs``); only when the payload-free
                tree omitted it does this fetch lazily by ``spanId``
                through the memoized ``fetch_span_output``. Absence of the
                ``output``/``outputMeta`` keys (not a ``None`` value) is what
                distinguishes "no inline output" from "recorded output is None".
                Both the base "marked"/"all" path and an override's
                ``get_original_output`` go through here, so the memoization means
                a span read twice fetches once.
                """
                has_inline = "output" in mock_entry or "outputMeta" in mock_entry
                if (
                    not has_inline
                    and fetch_span_output is not None
                    and mock_entry.get("spanId")
                ):
                    return fetch_span_output(mock_entry["spanId"])
                output = mock_entry.get("output")
                output_meta = mock_entry.get("outputMeta")
                if output_meta is not None:
                    output = restore_output(output, output_meta)
                return output

            def _plan_sandbox(
                replay_ctx: dict[str, Any] | None,
                is_root_span: bool,
                variant: str | None,
                live: bool = False,
            ) -> tuple[Any, ...] | None:
                session = (replay_ctx or {}).get(SANDBOX_SESSION_KEY)
                if session is None:
                    session = seeding_session()
                if session is None or is_root_span:
                    return None
                node = SpanNodeMeta(
                    trace_function_key=trace_function_key,
                    span_name=span_name,
                    type=span_type,
                    variant=variant,
                )
                sandbox = session.find(node)
                if sandbox is None or is_live_sandbox(sandbox) != live:
                    return None
                if (
                    live
                    and replay_ctx is None
                    and not serves_recording_in_seed(sandbox)
                ):
                    return None
                if service_calls.current_call() is None:
                    if sends_for_real(sandbox):
                        return RUNS_FOR_REAL
                    if leaves_calls_to_the_service(sandbox):
                        return None
                return ("sandbox", session, sandbox, node)

            def _plan_live_sandbox(
                is_root_span: bool, variant: str | None
            ) -> tuple[Any, ...] | None:
                plan = _plan_sandbox(
                    _replay_context.get(), is_root_span, variant, live=True
                )
                return None if plan == RUNS_FOR_REAL else plan

            def _live_sandbox_call(
                plan: tuple[Any, ...],
                new_stack: list[SpanContext],
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
            ) -> tuple[Any, Any, MockOverrideCtx, Callable[[dict[str, Any]], None]]:
                _, session, sandbox, node = plan

                def no_original_output() -> Any:
                    raise RuntimeError(
                        f"The {sandbox.name} sandbox runs each call for real; "
                        "there is no recorded output to read."
                    )

                def attach_access(access: dict[str, Any]) -> None:
                    new_stack[-1]["sandboxAccess"] = access

                CurrentSpan(new_stack[-1]).add_context({"sandbox": sandbox.name})
                call = MockOverrideCtx(
                    node=node,
                    inputs=list(args),
                    kwargs=dict(kwargs),
                    get_original_output=no_original_output,
                )
                return session, sandbox, call, attach_access

            def _send_live_sandbox_span(
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                result: Any,
                error: str | None,
            ) -> None:
                _safe_send_span(
                    new_stack[-1],
                    **base_params,
                    result=result,
                    error=error,
                    ended_at=_get_ended_at(),
                    mocked=True,
                    mock_target="output",
                    mock_source="sandbox",
                )

            def _send_live_sandbox_failure(
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                error: BaseException,
            ) -> None:
                _send_live_sandbox_span(
                    new_stack,
                    base_params,
                    None,
                    str(error) or error.__class__.__name__,
                )

            def _answer_live_sandbox(
                plan: tuple[Any, ...],
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
            ) -> Any:
                session, sandbox, call, attach_access = _live_sandbox_call(
                    plan, new_stack, args, kwargs
                )
                try:
                    result = session.answer_live(
                        sandbox,
                        call,
                        lambda: _run_with_span_stack(
                            new_stack, lambda: fn(*args, **kwargs)
                        ),
                        _attach_to_trace_root,
                        attach_access,
                    )
                except BaseException as error:
                    _send_live_sandbox_failure(new_stack, base_params, error)
                    raise
                output, finalize_error = (
                    _run_finalize(finalize, result)
                    if finalize is not None
                    else (result, None)
                )
                _send_live_sandbox_span(new_stack, base_params, output, finalize_error)
                return result

            async def _answer_live_sandbox_async(
                plan: tuple[Any, ...],
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
            ) -> Any:
                session, sandbox, call, attach_access = _live_sandbox_call(
                    plan, new_stack, args, kwargs
                )

                async def run() -> Any:
                    token = _span_stack.set(new_stack)
                    try:
                        return await fn(*args, **kwargs)  # type: ignore[misc]
                    finally:
                        _span_stack.reset(token)

                try:
                    result = await session.answer_live_async(
                        sandbox, call, run, _attach_to_trace_root, attach_access
                    )
                except BaseException as error:
                    _send_live_sandbox_failure(new_stack, base_params, error)
                    raise
                output, finalize_error = (
                    await _run_finalize_async(finalize, result)
                    if finalize is not None
                    else (result, None)
                )
                _send_live_sandbox_span(new_stack, base_params, output, finalize_error)
                return result

            def _plan_mock_replay(
                is_root_span: bool,
                variant: str | None,
                variant_chain: VariantChain,
                args: tuple[Any, ...],
            ) -> tuple[Any, ...] | None:
                """Decide whether this child span is mocked, WITHOUT doing any
                blocking work.

                Advances the per-(key, name) call counter and runs the override
                match / base-strategy eligibility check, all synchronously. The
                counter advance MUST stay on the caller's thread (the event loop
                for async roots): a scenario run executes sibling spans concurrently via
                ``asyncio.gather``, and moving the read-modify-write off the loop
                would let two same-(key, name) children reuse one mock index. The
                actual output fetch and any override value function (both of which
                can block on HTTP) are deferred to :func:`_execute_mock_plan`, so
                only that part is safe to offload.

                Returns ``None`` when the span runs real code, otherwise an
                override-chain plan or a base-strategy plan.
                """
                replay_ctx = _replay_context.get()
                sandbox_plan = _plan_sandbox(replay_ctx, is_root_span, variant)
                call_index, mock_entry = MATCHER.claim(
                    replay_ctx,
                    trace_function_key=trace_function_key,
                    span_name=span_name,
                    is_root_span=is_root_span,
                    match_arguments=match_arguments,
                    arguments=args[0] if args else None,
                    variant_chain=variant_chain,
                    next_when_unmatched=tool_fallback == NEXT_RECORDED,
                )
                if sandbox_plan == RUNS_FOR_REAL:
                    return None
                if sandbox_plan is not None:
                    return sandbox_plan
                if call_index is None:
                    return None
                matched_chain = MATCHER.matched_variant_chain(replay_ctx, variant_chain)
                fetch_span_output = replay_ctx.get("fetch_span_output")  # type: ignore[union-attr]

                # Override chain: overrides win over the base strategy. The root
                # span is already excluded (call_index is None for it), so an
                # override that matches the root key never applies. The matcher
                # runs on structural metadata only (no output), so it stays here
                # in the non-blocking plan.
                overrides = replay_ctx.get("mock_overrides") or []  # type: ignore[union-attr]
                if overrides:
                    node = SpanNodeMeta(
                        trace_function_key=trace_function_key,
                        span_name=span_name,
                        type=span_type,
                        original_span_id=(
                            mock_entry.get("sourceSpanId") if mock_entry else None
                        ),
                        variant=variant,
                    )
                    matched = [
                        o for o in overrides if subtree.unrecorded(o.match, node)
                    ]
                    if matched:
                        return (
                            "overrides",
                            matched,
                            node,
                            call_index,
                            mock_entry,
                            fetch_span_output,
                            replay_ctx.get("mock_strategy"),  # type: ignore[union-attr]
                            mock_on_replay,
                            matched_chain,
                        )

                # Base strategy fallthrough.
                strategy = replay_ctx.get("mock_strategy")  # type: ignore[union-attr]
                if strategy == "marked":
                    if not mock_on_replay:
                        return None
                elif strategy != "all":
                    return None
                if not mock_entry and placeholder_when_unrecorded is not None:
                    return ("placeholder",)
                if not mock_entry and runs_when_unrecorded and strategy == "marked":
                    return ("live",)
                if not mock_entry:
                    raise missing_recording(call_index, matched_chain, args)
                return ("base", mock_entry, fetch_span_output)

            def missing_recording(
                call_index: int, matched_chain: VariantChain, args: tuple[Any, ...]
            ) -> MissingRecordingError:
                if not match_arguments or not args:
                    return _missing_recording_error(
                        trace_function_key, span_name, call_index, matched_chain
                    )
                recorded = MATCHER.recorded_arguments(
                    _replay_context.get() or {},
                    counter_key(trace_function_key, span_name, matched_chain),
                )
                return _missing_recording_error(
                    trace_function_key,
                    span_name,
                    call_index,
                    matched_chain,
                    f" The call's arguments were {shown_arguments(args[0])}. "
                    f"{recorded_calls_description(recorded)}",
                    recorded,
                )

            def _note_other_arguments(
                span_context: SpanContext,
                mock_entry: dict[str, Any],
                args: tuple[Any, ...],
            ) -> None:
                recorded = mock_entry.get(OTHER_ARGUMENTS)
                if recorded is None:
                    return
                record_tool_name(
                    span_context["traceId"], NEXT_RECORDED_TOOLS_KEY, span_name
                )
                span = CurrentSpan(span_context)
                span.set_metadata({NEXT_RECORDED_SPAN_KEY: True})
                span.add_context(
                    {
                        "recordedArguments": json.loads(recorded),
                        "replayedArguments": args[0],
                    }
                )

            def _note_unmatched_arguments(
                span_context: SpanContext, args: tuple[Any, ...]
            ) -> None:
                if tool_fallback is None or not args:
                    return
                recorded = MATCHER.recorded_arguments(
                    _replay_context.get() or {},
                    MATCHER.key_for(
                        _replay_context.get(),
                        trace_function_key=trace_function_key,
                        span_name=span_name,
                        variant_chain=span_context.get("variantChain", ()),
                    ),
                )
                distinct = list(dict.fromkeys(recorded or []))
                CurrentSpan(span_context).add_context(
                    {
                        "unmatchedRecordedArguments": [
                            json.loads(text)
                            for text in distinct[:MAX_RECORDED_CALLS_SHOWN]
                        ],
                        "replayedArguments": args[0],
                    }
                )

            def _placeholder_output(span_context: SpanContext) -> Any:
                record_tool_name(
                    span_context["traceId"], UNRECORDED_TOOLS_KEY, span_name
                )
                CurrentSpan(span_context).set_metadata({PLACEHOLDER_SPAN_KEY: True})
                return placeholder_when_unrecorded()  # type: ignore[misc]

            def _run_live_tool(new_stack: list[SpanContext]) -> Any:
                span_context = new_stack[-1]
                record_tool_name(span_context["traceId"], LIVE_TOOLS_KEY, span_name)
                CurrentSpan(span_context).set_metadata({LIVE_TOOL_SPAN_KEY: True})
                return NO_MOCK_OVERRIDE

            def _send_placeholder(
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                args: tuple[Any, ...],
            ) -> Any:
                output = _placeholder_output(new_stack[-1])
                _note_unmatched_arguments(new_stack[-1], args)
                _safe_send_span(
                    new_stack[-1],
                    **base_params,
                    result=output,
                    error=None,
                    ended_at=_get_ended_at(),
                    mocked=True,
                    mock_target="output",
                )
                return output

            def _execute_mock_plan(
                plan: tuple[Any, ...],
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
            ) -> Any:
                """Run a plan from :func:`_plan_mock_replay` and return the injected
                output, recording a ``mocked=True`` span.

                This is the part that can block on HTTP (the lazy recorded-output
                fetch, or an override value function calling ``get_original_output``),
                so the async wrapper offloads it to a worker thread. The counter has
                already advanced in the plan step, so running here off the loop is
                race-free.
                """
                kind = plan[0]
                if kind == "placeholder":
                    return _send_placeholder(new_stack, base_params, args)
                if kind == "live":
                    return _run_live_tool(new_stack)
                if kind == "sandbox":
                    _, session, sandbox, node = plan

                    def no_original_output() -> Any:
                        raise RuntimeError(
                            f"The {sandbox.name} sandbox answers from its own "
                            "state; read the original trace in its start "
                            "function instead of get_original_output()."
                        )

                    def attach_access(access: dict[str, Any]) -> None:
                        new_stack[-1]["sandboxAccess"] = access

                    try:
                        answered = session.answer(
                            sandbox,
                            MockOverrideCtx(
                                node=node,
                                inputs=list(args),
                                kwargs=dict(kwargs),
                                get_original_output=no_original_output,
                            ),
                            _attach_to_trace_root,
                            attach_access,
                        )
                    except Exception as error:
                        CurrentSpan(new_stack[-1]).add_context(
                            {"sandbox": sandbox.name}
                        )
                        _safe_send_span(
                            new_stack[-1],
                            **base_params,
                            result=None,
                            error=str(error) or error.__class__.__name__,
                            ended_at=_get_ended_at(),
                            mocked=True,
                            mock_target="output",
                            mock_source="sandbox",
                        )
                        raise
                    CurrentSpan(new_stack[-1]).add_context({"sandbox": sandbox.name})
                    _safe_send_span(
                        new_stack[-1],
                        **base_params,
                        result=answered,
                        error=None,
                        ended_at=_get_ended_at(),
                        mocked=True,
                        mock_target="output",
                        mock_source="sandbox",
                    )
                    return answered
                if kind == "overrides":
                    (
                        _,
                        matched_overrides,
                        node,
                        call_index,
                        mock_entry,
                        fetch_span_output,
                        strategy,
                        mock_on_replay,
                        matched_chain,
                    ) = plan

                    def get_original_output() -> Any:
                        if not mock_entry:
                            raise RuntimeError(
                                "mock_override.get_original_output() has no "
                                f"recorded output for span '{trace_function_key}'"
                                f":'{span_name}': the live span has no "
                                "counterpart in the original trace."
                            )
                        return _resolve_recorded_output(mock_entry, fetch_span_output)

                    ctx = MockOverrideCtx(
                        node=node,
                        inputs=list(args),
                        kwargs=dict(kwargs),
                        get_original_output=get_original_output,
                    )
                    kind = "override"
                    for matched in matched_overrides:
                        raw_value = matched.value
                        injected = (
                            subtree.unrecorded(raw_value, ctx)
                            if callable(raw_value)
                            else raw_value
                        )
                        if injected is not NO_MOCK_OVERRIDE:
                            break
                    else:
                        should_mock = strategy == "all" or (
                            strategy == "marked" and mock_on_replay
                        )
                        if not should_mock:
                            return NO_MOCK_OVERRIDE
                        if not mock_entry and placeholder_when_unrecorded is not None:
                            return _send_placeholder(new_stack, base_params, args)
                        if (
                            not mock_entry
                            and runs_when_unrecorded
                            and strategy == "marked"
                        ):
                            return _run_live_tool(new_stack)
                        if not mock_entry:
                            raise missing_recording(call_index, matched_chain, args)
                        injected = _resolve_recorded_output(
                            mock_entry, fetch_span_output
                        )
                        kind = "base"
                        _note_other_arguments(new_stack[-1], mock_entry, args)
                else:
                    _, mock_entry, fetch_span_output = plan
                    injected = _resolve_recorded_output(mock_entry, fetch_span_output)
                    _note_other_arguments(new_stack[-1], mock_entry, args)

                _safe_send_span(
                    new_stack[-1],
                    **base_params,
                    result=injected,
                    error=None,
                    ended_at=_get_ended_at(),
                    mocked=True,
                    # Both paths short-circuit the call, so the target is always
                    # the output; only where the value came from differs.
                    mock_target="output",
                    mock_source="override" if kind == "override" else "recorded",
                )
                return injected

            def _check_mock_replay(
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                is_root_span: bool,
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
            ) -> tuple[bool, Any]:
                """Short-circuit a child span during a scenario run (synchronous path).

                Plans and executes in one call. Returns ``(True, output)`` when
                this span is mocked, ``(False, None)`` otherwise. When mocked,
                records the span so the experiment reflects the mocked execution.
                """
                selective = (_replay_context.get() or {}).get("selective_replay")
                if selective is not None:
                    mocked, output = selective.enter(
                        trace_function_key=trace_function_key,
                        span_name=span_name,
                        span_id=base_params["span_id"],
                        parent_span_id=base_params["parent_span_id"],
                        inputs=list(base_params["raw_args"]),
                        kwargs=kwargs,
                        safety_mock=mock_on_replay,
                        can_reuse_output=finalize is None
                        and not is_async_gen
                        and not inspect.isgeneratorfunction(fn)
                        and base_params["variant"] is None,
                        reuse_allowed=replay_reusable is True,
                    )
                    if mocked:
                        _safe_send_span(
                            new_stack[-1],
                            **base_params,
                            result=output,
                            error=None,
                            ended_at=_get_ended_at(),
                            mocked=True,
                            mock_target="output",
                            mock_source="recorded",
                        )
                    return mocked, output
                plan = _plan_mock_replay(
                    is_root_span,
                    base_params["variant"],
                    new_stack[-1].get("variantChain", ()),
                    args,
                )
                if plan is None:
                    return False, None
                output = _execute_mock_plan(plan, new_stack, base_params, args, kwargs)
                if output is NO_MOCK_OVERRIDE:
                    return False, None
                return True, output

            def _safe_build_span_context(
                args: tuple[Any, ...], kwargs: dict[str, Any]
            ) -> tuple[list[SpanContext], dict[str, Any], bool] | None:
                """Run ``_build_span_context`` fail-open.

                Tracing is a side-channel: if span setup fails for any reason,
                the user's function must still run. Returns the build result, or
                ``None`` when nested-only capture has no parent or setup failed,
                signaling the caller to run the wrapped function untraced.
                ``_build_span_context`` registers trace state only as its final
                mutating step, so an exception here happens before registration
                and leaves no orphaned state to clean up.
                """
                try:
                    return _build_span_context(args, kwargs)
                except MixedTracingError:
                    raise
                except Exception:
                    # During replay (a controlled eval) a setup failure must
                    # surface, not silently run untraced: swallowing it would
                    # execute the real function with real side effects and skew
                    # the experiment. The never-crash fallback is for production
                    # hosts only.
                    if _replay_context.get():
                        raise
                    warn_once(
                        f"span-setup:{trace_function_key}",
                        f"span setup failed for '{trace_function_key}'; this "
                        "call runs untraced. Your function still executes and "
                        "returns normally.",
                    )
                    return None

            def _safe_check_mock_replay(
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                is_root_span: bool,
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
            ) -> tuple[bool, Any]:
                """Run ``_check_mock_replay`` fail-open in production.

                In production this never runs a mock (no scenario run in progress), so
                the guard only matters during a scenario run. There a malformed mock
                tree must surface, not silently run the real function: swallowing it
                would produce real side effects and skew the mock call counter,
                defeating the scenario run. So we re-raise during a scenario run and
                only degrade to "unmocked" if somehow reached outside it.
                """
                try:
                    return _check_mock_replay(
                        new_stack, base_params, is_root_span, args, kwargs
                    )
                except Exception:
                    if _replay_context.get():
                        self.http_client.trace_completion.abort(
                            base_params["trace_id"], base_params["span_id"]
                        )
                        raise
                    if seeding_session() is not None:
                        raise
                    warn_once(
                        f"mock-replay:{trace_function_key}",
                        f"mock lookup failed during a scenario run for '{trace_function_key}'; "
                        "running the real function instead of a recorded output.",
                    )
                    return False, None

            def refuse_generator_mock(
                new_stack: list[SpanContext],
                base_params: dict[str, Any],
                is_root_span: bool,
                args: tuple[Any, ...],
                kwargs: dict[str, Any],
                kind: str,
            ) -> None:
                span_ctx = new_stack[-1]
                call_index: int | None = None
                replay_ctx = _replay_context.get()
                if (replay_ctx or {}).get("selective_replay") is not None:
                    _safe_check_mock_replay(
                        new_stack, base_params, is_root_span, args, kwargs
                    )
                variant_chain = span_ctx.get("variantChain", ())
                call_index, _ = MATCHER.claim(
                    replay_ctx,
                    trace_function_key=trace_function_key,
                    span_name=span_name,
                    is_root_span=is_root_span,
                    variant_chain=variant_chain,
                )
                strategy = (replay_ctx or {}).get("mock_strategy")
                base_selected = strategy == "all" or (
                    strategy == "marked" and mock_on_replay
                )

                overrides = (replay_ctx or {}).get("mock_overrides") or []
                override_selected = False
                if overrides and call_index is not None:
                    matched_key = MATCHER.key_for(
                        replay_ctx,
                        trace_function_key=trace_function_key,
                        span_name=span_name,
                        variant_chain=variant_chain,
                    )
                    mock_entry = (replay_ctx.get("mock_tree") or {}).get(
                        f"{matched_key}:{call_index}"
                    )
                    node = SpanNodeMeta(
                        trace_function_key=trace_function_key,
                        span_name=span_name,
                        type=span_type,
                        original_span_id=(
                            mock_entry.get("sourceSpanId") if mock_entry else None
                        ),
                        variant=base_params["variant"],
                    )

                    def get_original_output() -> Any:
                        if not mock_entry:
                            raise RuntimeError(
                                "mock_override.get_original_output() has no "
                                f"recorded output for span '{trace_function_key}'"
                                f":'{span_name}': the live span has no "
                                "counterpart in the original trace."
                            )
                        return _resolve_recorded_output(
                            mock_entry, replay_ctx.get("fetch_span_output")
                        )

                    override_ctx = MockOverrideCtx(
                        node=node,
                        inputs=list(args),
                        kwargs=dict(kwargs),
                        get_original_output=get_original_output,
                    )
                    for override in overrides:
                        if not subtree.unrecorded(override.match, node):
                            continue
                        raw_value = override.value
                        injected = (
                            subtree.unrecorded(raw_value, override_ctx)
                            if callable(raw_value)
                            else raw_value
                        )
                        if injected is not NO_MOCK_OVERRIDE:
                            override_selected = True
                            break

                if base_selected or override_selected:
                    self.http_client.trace_completion.abort(
                        span_ctx["traceId"], span_ctx["spanId"]
                    )
                    raise RuntimeError(
                        f"The mock strategy selected {kind} span "
                        f"'{trace_function_key}:{span_name}' for mocking, but "
                        f"{kind} spans cannot be mocked. The real span "
                        "was not executed; move unsafe work to a mockable sync "
                        "or coroutine descendant."
                    )

            if is_sync_gen:

                @functools.wraps(fn)
                def sync_gen_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
                    if not self._should_record():
                        yield from fn(*args, **kwargs)
                        return
                    if (
                        may_wait_for_simulation_plan
                        and self._awaits_first_simulation_plan_read()
                    ):
                        with contextlib.suppress(RuntimeError):
                            self._simulation_plan.wait_for_first_read()
                    setup = _safe_build_span_context(args, kwargs)
                    if setup is None:
                        yield from fn(*args, **kwargs)
                        return
                    new_stack, base_params, is_root_span = setup
                    span_ctx = new_stack[-1]
                    refuse_generator_mock(
                        new_stack, base_params, is_root_span, args, kwargs, "generator"
                    )

                    yielded: list[Any] = []
                    return_value: Any = None
                    error_msg: str | None = None
                    iterator = fn(*args, **kwargs)
                    borrowed = subtree.borrowed_span(
                        monitored_code,
                        span_ctx["traceId"],
                        span_ctx["spanId"],
                        name=span_name if mirror_in_enclosing_traces else None,
                        span_type=span_type,
                        **call_in_enclosing_traces(base_params["raw_args"], kwargs),
                        experiment_id=base_params["experiment_id"],
                        variant=base_params["variant"],
                        details=span_ctx,
                    )

                    try:
                        while True:
                            token = _span_stack.set(new_stack)
                            try:
                                with borrowed:
                                    try:
                                        value = next(iterator)
                                    except StopIteration as stop:
                                        return_value = stop.value
                                        return
                            finally:
                                _span_stack.reset(token)
                            yielded.append(value)
                            yield value
                    except Exception as e:
                        error_msg = describe_error(e)
                        raise
                    finally:
                        token = _span_stack.set(new_stack)
                        try:
                            try:
                                with borrowed:
                                    iterator.close()
                            except Exception as e:
                                error_msg = describe_error(e)
                                raise
                            finally:
                                if finalize is not None and error_msg is None:
                                    output, send_error = _run_finalize(
                                        finalize, yielded
                                    )
                                else:
                                    output = {
                                        "yielded": yielded,
                                        "return": return_value,
                                    }
                                    send_error = error_msg
                                borrowed.emit(output, send_error)
                                _safe_send_span(
                                    span_ctx,
                                    **base_params,
                                    result=output,
                                    error=send_error,
                                    ended_at=_get_ended_at(),
                                )
                        finally:
                            with contextlib.suppress(ValueError):
                                _span_stack.reset(token)

                sync_gen_wrapper._bitfab_wrapped = True  # type: ignore[attr-defined]
                sync_gen_wrapper._bitfab_options = options  # type: ignore[attr-defined]
                sync_gen_wrapper._bitfab_trace_function_key = trace_function_key  # type: ignore[attr-defined]
                return sync_gen_wrapper  # type: ignore[return-value]
            elif is_async_gen:
                # Async-generator functions (`async def fn(...): yield ...`) return
                # an async generator synchronously, so the sync_wrapper branch would
                # close the span before the body ever ran - every nested with_span
                # inside the body would then become its own root trace. Iterate the
                # generator inside the span context and send the span once after
                # iteration completes (or errors).
                @functools.wraps(fn)
                async def async_gen_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
                    # Decided per call, never at decoration: the key can load
                    # after this wrapper is built, and a replay item records
                    # with capture off.
                    if not self._should_record():
                        async for value in fn(*args, **kwargs):
                            yield value
                        return
                    if (
                        may_wait_for_simulation_plan
                        and self._awaits_first_simulation_plan_read()
                    ):
                        with contextlib.suppress(RuntimeError):
                            await asyncio.to_thread(
                                self._simulation_plan.wait_for_first_read
                            )
                    setup = _safe_build_span_context(args, kwargs)
                    if setup is None:
                        # Span setup failed: stream the user's generator
                        # directly, untraced, so the call still works.
                        async for value in fn(*args, **kwargs):
                            yield value
                        return
                    new_stack, base_params, is_root_span = setup
                    span_ctx = new_stack[-1]

                    refuse_generator_mock(
                        new_stack,
                        base_params,
                        is_root_span,
                        args,
                        kwargs,
                        "async-generator",
                    )

                    yielded: list[Any] = []
                    return_value: Any = None
                    error_msg: str | None = None
                    sent = False
                    iterator = fn(*args, **kwargs)
                    borrowed = subtree.borrowed_span(
                        monitored_code,
                        span_ctx["traceId"],
                        span_ctx["spanId"],
                        name=span_name if mirror_in_enclosing_traces else None,
                        span_type=span_type,
                        **call_in_enclosing_traces(base_params["raw_args"], kwargs),
                        experiment_id=base_params["experiment_id"],
                        variant=base_params["variant"],
                        details=span_ctx,
                    )

                    try:
                        while True:
                            token = _span_stack.set(new_stack)
                            try:
                                with borrowed:
                                    try:
                                        value = await iterator.__anext__()
                                    except StopAsyncIteration:
                                        return
                            finally:
                                _span_stack.reset(token)
                            yielded.append(value)
                            yield value
                    except asyncio.CancelledError as e:
                        error_msg = str(e) or e.__class__.__name__
                        raise
                    except Exception as e:
                        error_msg = describe_error(e)
                        raise
                    finally:
                        token = _span_stack.set(new_stack)
                        try:
                            try:
                                with borrowed:
                                    await iterator.aclose()
                            except asyncio.CancelledError as e:
                                error_msg = str(e) or e.__class__.__name__
                                raise
                            except Exception as e:
                                error_msg = describe_error(e)
                                raise
                            finally:
                                if not sent:
                                    sent = True
                                    try:
                                        # finalize (when set and the generator didn't
                                        # error) turns the collected chunks into a
                                        # serializable summary; otherwise record the
                                        # raw collected output.
                                        if finalize is not None and error_msg is None:
                                            (
                                                output,
                                                finalize_error,
                                            ) = await _run_finalize_async(
                                                finalize, yielded
                                            )
                                            send_error = finalize_error
                                        else:
                                            output = {
                                                "yielded": yielded,
                                                "return": return_value,
                                            }
                                            send_error = error_msg
                                    except asyncio.CancelledError as e:
                                        _safe_send_span(
                                            span_ctx,
                                            **base_params,
                                            result=None,
                                            error=str(e) or e.__class__.__name__,
                                            ended_at=_get_ended_at(),
                                        )
                                        raise
                                    else:
                                        borrowed.emit(output, send_error)
                                        _safe_send_span(
                                            span_ctx,
                                            **base_params,
                                            result=output,
                                            error=send_error,
                                            ended_at=_get_ended_at(),
                                        )
                        finally:
                            with contextlib.suppress(ValueError):
                                _span_stack.reset(token)

                async_gen_wrapper._bitfab_wrapped = True  # type: ignore[attr-defined]
                async_gen_wrapper._bitfab_options = options  # type: ignore[attr-defined]
                async_gen_wrapper._bitfab_trace_function_key = trace_function_key  # type: ignore[attr-defined]
                return async_gen_wrapper  # type: ignore[return-value]
            elif is_async:

                @functools.wraps(fn)
                async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
                    # Decided per call, never at decoration: the key can load
                    # after this wrapper is built, and a replay item records
                    # with capture off.
                    if not self._should_record():
                        return await fn(*args, **kwargs)
                    if (
                        may_wait_for_simulation_plan
                        and self._awaits_first_simulation_plan_read()
                    ):
                        with contextlib.suppress(RuntimeError):
                            await asyncio.to_thread(
                                self._simulation_plan.wait_for_first_read
                            )
                    setup = _safe_build_span_context(args, kwargs)
                    if setup is None:
                        # Span setup failed: run untraced so the call still works.
                        return await fn(*args, **kwargs)
                    new_stack, base_params, is_root_span = setup
                    span_ctx = new_stack[-1]

                    live_plan = _plan_live_sandbox(is_root_span, base_params["variant"])
                    if live_plan is not None:
                        return await _answer_live_sandbox_async(  # type: ignore[no-any-return]
                            live_plan, new_stack, base_params, args, kwargs
                        )

                    # Executing a mock plan can block on HTTP (the lazy
                    # recorded-output fetch for a non-"all" replay tree, or an
                    # async override value function). An async root is awaited directly
                    # on the event loop and replay runs items concurrently via
                    # asyncio.gather, so that blocking work would stall every other
                    # in-flight item. When the lazy fetcher is active, PLAN
                    # synchronously on the loop (this advances the per-(key, name)
                    # counter, which must not race across gather'd sibling spans),
                    # then offload only the blocking EXECUTE to a worker thread
                    # (asyncio.to_thread propagates the replay contextvar). The
                    # counter has already advanced before the await, so the
                    # offload is race-free. Otherwise no path blocks, so run the
                    # combined check inline and skip the thread hop.
                    replay_ctx = _replay_context.get()
                    if replay_ctx is not None and (
                        replay_ctx.get("fetch_span_output") is not None
                    ):
                        # In replay a plan/execute failure must surface (it skews
                        # the experiment), so no fail-open guard here: this branch
                        # only runs under an active replay context.
                        try:
                            plan = _plan_mock_replay(
                                is_root_span,
                                base_params["variant"],
                                span_ctx.get("variantChain", ()),
                                args,
                            )
                            if plan is not None:
                                mocked_output = await asyncio.to_thread(
                                    _execute_mock_plan,
                                    plan,
                                    new_stack,
                                    base_params,
                                    args,
                                    kwargs,
                                )
                                if mocked_output is not NO_MOCK_OVERRIDE:
                                    return mocked_output  # type: ignore[no-any-return]
                        except Exception:
                            self.http_client.trace_completion.abort(
                                span_ctx["traceId"], span_ctx["spanId"]
                            )
                            raise
                    else:
                        mocked, mocked_output = _safe_check_mock_replay(
                            new_stack, base_params, is_root_span, args, kwargs
                        )
                        if mocked:
                            return mocked_output  # type: ignore[no-any-return]

                    token = _span_stack.set(new_stack)
                    try:
                        with (
                            subtree.borrowed_span(
                                monitored_code,
                                span_ctx["traceId"],
                                span_ctx["spanId"],
                                name=span_name if mirror_in_enclosing_traces else None,
                                span_type=span_type,
                                **call_in_enclosing_traces(
                                    base_params["raw_args"], kwargs
                                ),
                                experiment_id=base_params["experiment_id"],
                                variant=base_params["variant"],
                                details=span_ctx,
                            ) as borrowed,
                            node_stream_slot(owns_llm_call) as node_streams,
                        ):
                            result = await fn(*args, **kwargs)
                        if node_streams:
                            _end_when_stream_ends(
                                node_streams[0], span_ctx, borrowed, base_params
                            )
                            return result
                        try:
                            if finalize is not None:
                                output, finalize_error = await _run_finalize_async(
                                    finalize, result
                                )
                            else:
                                output, finalize_error = result, None
                        except BaseException as e:
                            borrowed.emit(None, str(e) or e.__class__.__name__)
                            raise
                        borrowed.emit(output, finalize_error)
                        _safe_send_span(
                            span_ctx,
                            **base_params,
                            result=output,
                            error=finalize_error,
                            ended_at=_get_ended_at(),
                        )
                        return result
                    except asyncio.CancelledError as e:
                        _safe_send_span(
                            span_ctx,
                            **base_params,
                            result=None,
                            error=str(e) or e.__class__.__name__,
                            ended_at=_get_ended_at(),
                        )
                        raise
                    except Exception as e:
                        _safe_send_span(
                            span_ctx,
                            **base_params,
                            result=None,
                            error=describe_error(e),
                            ended_at=_get_ended_at(),
                        )
                        raise
                    finally:
                        _span_stack.reset(token)

                async_wrapper._bitfab_wrapped = True  # type: ignore[attr-defined]
                async_wrapper._bitfab_options = options  # type: ignore[attr-defined]
                async_wrapper._bitfab_trace_function_key = trace_function_key  # type: ignore[attr-defined]
                return async_wrapper  # type: ignore[return-value]
            else:

                @functools.wraps(fn)
                def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
                    # Decided per call, never at decoration: the key can load
                    # after this wrapper is built, and a replay item records
                    # with capture off.
                    if not self._should_record():
                        return fn(*args, **kwargs)
                    if (
                        may_wait_for_simulation_plan
                        and not _on_event_loop_thread()
                        and self._awaits_first_simulation_plan_read()
                    ):
                        self._simulation_plan.wait_for_first_read()
                    setup = _safe_build_span_context(args, kwargs)
                    if setup is None:
                        # Span setup failed: run untraced so the call still works.
                        return fn(*args, **kwargs)
                    new_stack, base_params, is_root_span = setup
                    span_ctx = new_stack[-1]

                    live_plan = _plan_live_sandbox(is_root_span, base_params["variant"])
                    if live_plan is not None:
                        return _answer_live_sandbox(  # type: ignore[no-any-return]
                            live_plan, new_stack, base_params, args, kwargs
                        )

                    mocked, mocked_output = _safe_check_mock_replay(
                        new_stack, base_params, is_root_span, args, kwargs
                    )
                    if mocked:
                        return mocked_output  # type: ignore[no-any-return]

                    def execute() -> T:
                        with (
                            subtree.borrowed_span(
                                monitored_code,
                                span_ctx["traceId"],
                                span_ctx["spanId"],
                                name=span_name if mirror_in_enclosing_traces else None,
                                span_type=span_type,
                                **call_in_enclosing_traces(
                                    base_params["raw_args"], kwargs
                                ),
                                experiment_id=base_params["experiment_id"],
                                variant=base_params["variant"],
                                details=span_ctx,
                            ) as borrowed,
                            node_stream_slot(owns_llm_call) as node_streams,
                        ):
                            result = fn(*args, **kwargs)
                        if node_streams:
                            _end_when_stream_ends(
                                node_streams[0], span_ctx, borrowed, base_params
                            )
                            return result
                        try:
                            if finalize is not None:
                                output, finalize_error = _run_finalize(finalize, result)
                            else:
                                output, finalize_error = result, None
                        except BaseException as e:
                            borrowed.emit(None, str(e) or e.__class__.__name__)
                            raise
                        borrowed.emit(output, finalize_error)
                        _safe_send_span(
                            span_ctx,
                            **base_params,
                            result=output,
                            error=finalize_error,
                            ended_at=_get_ended_at(),
                        )
                        return result

                    try:
                        return _run_with_span_stack(new_stack, execute)
                    except Exception as e:
                        _safe_send_span(
                            span_ctx,
                            **base_params,
                            result=None,
                            error=describe_error(e),
                            ended_at=_get_ended_at(),
                        )
                        raise

                sync_wrapper._bitfab_wrapped = True  # type: ignore[attr-defined]
                sync_wrapper._bitfab_options = options  # type: ignore[attr-defined]
                sync_wrapper._bitfab_trace_function_key = trace_function_key  # type: ignore[attr-defined]
                return sync_wrapper  # type: ignore[return-value]

        return decorator

    def node(
        self,
        *,
        name: str | None = None,
        type: SpanType | None = None,
        capture: bool = True,
        test_run_id: str | None = None,
        mock_on_replay: bool | None = None,
        replay_reusable: bool = False,
        finalize: Callable[[Any], Any] | None = None,
        variant: str | Callable[..., str | None] | None = None,
        experiment_id: str | None = None,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        """Configure a function discovered beneath :meth:`trace`.

        ``node`` mirrors the applicable :meth:`span` options, but never creates
        a span or trace on its own. Outside an active ``trace`` call the
        decorated function runs exactly as written. Inside one, the enclosing
        trace owns capture, parenting, and mocking behavior for the node.
        ``node`` belongs to the opt-out surface with ``trace``; entering it
        beneath an active ``span`` raises :class:`MixedTracingError`.

        Args:
            name: Captured node name. Defaults to the function name.
            type: Captured node type. Defaults to ``"llm"`` when the function
                is a generated BAML client method, a :meth:`wrap_baml` or
                :meth:`wrap_jev` wrapper, or a function named ``system_one``,
                and ``"custom"`` otherwise. On a BAML call the node is the
                call's only span and carries its prompt and usage. On a
                ``system_one`` call whose reply has a ``model`` and ``usage``,
                the node carries the Jev model, token counts, and duration.
            capture: Whether the enclosing trace captures this node. When
                False, the function is omitted and captured descendants attach
                to its nearest captured parent.
            test_run_id: Deprecated alias for ``experiment_id``.
            mock_on_replay: ``True`` marks the node for recorded-output
                mocking, ``False`` keeps it live, and ``None`` inherits the
                enclosing trace's ``mock_on_replay_default`` policy.
            replay_reusable: Experimental output-only subtree reuse; same
                lossless JSON and no-hidden-effects contract as :meth:`span`.
            finalize: Optional callable that records a serializable view of the
                result while returning the original result to the caller. Not
                used when the node is placed directly on a streamed LLM client
                call: the span records the assembled stream and its usage.
            variant: Tells apart calls sharing this node's name, such as one
                function running several times at once on a thread pool. A
                non-empty string, or a function that receives the call's
                arguments and returns one (or ``None`` for no variant). It is
                computed before the call runs, only inside an active trace.
                A scenario run matches recordings by name and variant before call
                order, and calls beneath the node only match recordings beneath
                the same name and variant.
            experiment_id: Optional experiment ID included on the captured node.

        Returns:
            A decorator that leaves the function untraced unless it runs under
            an active ``trace`` call.

        Raises:
            ValueError: If recorded-output mocking is requested for an
                uncaptured node, ``variant`` is not a non-empty string, a
                callable, or ``None``, or ``experiment_id`` and ``test_run_id``
                are both passed with different values.
            MixedTracingError: If the node runs beneath an active ``span``
                with no enclosing ``trace``.
        """
        experiment_id = resolve_experiment_id(
            experiment_id, test_run_id, where="Bitfab.node"
        )
        if not capture and (mock_on_replay is True or replay_reusable):
            raise ValueError(
                "client.node(capture=False) cannot use mock_on_replay=True or replay_reusable=True "
                "because an uncaptured node has no recorded output."
            )
        if (
            variant is not None
            and not callable(variant)
            and (not isinstance(variant, str) or not variant)
        ):
            raise ValueError(
                "client.node(variant=...) must be a non-empty string or a "
                "function of the call's arguments."
            )

        def decorator(fn: Callable[P, T]) -> Callable[P, T]:
            llm_call = (
                baml_auto_trace.resolve_call_target(fn)
                or jev.resolve_call_target(fn)
                or provider_calls.resolve_call_target(fn)
            )
            node_fn = fn if llm_call is None else llm_call
            calls_llm = (
                llm_call is not None or getattr(fn, "__name__", None) == jev.SYSTEM_ONE
            )
            span_type: SpanType = (
                type if type is not None else ("llm" if calls_llm else "custom")
            )
            options = {
                "name": name,
                "type": span_type,
                "capture": capture,
                "experiment_id": experiment_id,
                "mock_on_replay": mock_on_replay,
                "replay_reusable": replay_reusable,
                "variant": variant if isinstance(variant, str) else None,
            }
            configured = self._subtree_node_wrapper(
                node_fn,
                name=name,
                span_type=span_type,
                capture=capture,
                experiment_id=experiment_id,
                mock_on_replay=mock_on_replay,
                finalize=finalize,
                without_session=node_fn,
                guard_without_session=True,
                replay_reusable=replay_reusable,
                variant=variant,
                runs_as_trace_root=_is_trace_root(fn),
                owns_llm_call=llm_call is not None,
            )
            _node_wrapper_bodies[configured] = fn
            configured._bitfab_node = True  # type: ignore[attr-defined]
            configured._bitfab_node_options = options  # type: ignore[attr-defined]
            return configured

        return decorator

    def _current_variant_chain(self) -> VariantChain:
        stack = _span_stack.get()
        return stack[-1].get("variantChain", ()) if stack else ()

    def _cached_llm_call(
        self,
        cache: dict[Any, Callable[..., Any]],
        key: Any,
        build: Callable[[], Callable[..., Any]],
    ) -> Callable[..., Any]:
        existing = cache.get(key)
        if existing is not None:
            return existing
        with self._llm_auto_traced_lock:
            existing = cache.get(key)
            if existing is None:
                existing = build()
                cache[key] = existing
            return existing

    def _llm_auto_traced_call(
        self,
        span_name: str,
        original: Callable[..., Any],
        run: Callable[[str, Callable[..., Any]], Callable[..., Any]],
        key: Any = None,
    ) -> Callable[..., Any]:
        return self._cached_llm_call(
            self._llm_auto_traced,
            original if key is None else key,
            lambda: self._integration_span(
                span_name,
                name=span_name,
                type="llm",
                capture_when="nested",
                instrumentation="trace",
            )(run(span_name, original)),
        )

    def _baml_auto_traced_call(
        self, span_name: str, original: Callable[..., Any]
    ) -> Callable[..., Any]:
        return self._llm_auto_traced_call(span_name, original, self._baml_auto_run)

    def _baml_auto_run(
        self, span_name: str, original: Callable[..., Any]
    ) -> Callable[..., Any]:
        return self._cached_llm_call(
            self._llm_auto_runs,
            original,
            lambda: self._build_baml_auto_run(span_name, original),
        )

    def _jev_auto_traced_call(
        self, span_name: str, original: Callable[..., Any]
    ) -> Callable[..., Any]:
        return self._llm_auto_traced_call(span_name, original, self._jev_auto_run)

    def _jev_auto_run(
        self, span_name: str, original: Callable[..., Any]
    ) -> Callable[..., Any]:
        return self._cached_llm_call(
            self._llm_auto_runs,
            original,
            lambda: _build_jev_auto_run(span_name, original),
        )

    def _provider_auto_traced_call(
        self,
        call: provider_calls.ProviderCall,
        span_name: str,
        original: Callable[..., Any],
    ) -> Callable[..., Any]:
        return self._llm_auto_traced_call(
            span_name,
            original,
            lambda name, fn: self._provider_auto_run(call, name, fn),
            key=(call, original),
        )

    def _provider_auto_run(
        self,
        call: provider_calls.ProviderCall,
        span_name: str,
        original: Callable[..., Any],
    ) -> Callable[..., Any]:
        return self._cached_llm_call(
            self._llm_auto_runs,
            (call, original),
            lambda: _build_provider_auto_run(call, span_name, original),
        )

    def _build_baml_auto_run(
        self, span_name: str, original: Callable[..., Any]
    ) -> Callable[..., Any]:
        method_name = span_name.rsplit(".", 1)[-1]
        original_code = getattr(original, "__code__", None)

        def prepared(
            client: Any, args: tuple[Any, ...], kwargs: dict[str, Any]
        ) -> tuple[Any, tuple[Any, ...], dict[str, Any], list[Any]]:
            collector_cls = _load_baml_collector_class()
            if collector_cls is None:
                return None, (client, *args), kwargs, []
            try:
                collector = collector_cls("bitfab-baml-tracing")
                call_args, call_kwargs, existing = baml_auto_trace.with_collector(
                    client, original, args, kwargs, collector
                )
            except Exception:
                return None, (client, *args), kwargs, []
            return collector, call_args, call_kwargs, existing

        def recorded(collector: Any, existing: list[Any]) -> None:
            if collector is None:
                return
            baml_auto_trace.mark_recorded(existing)
            _record_baml_collector(collector)

        if inspect.iscoroutinefunction(original):

            async def run(self: Any, *args: Any, **kwargs: Any) -> Any:
                collector, call_args, call_kwargs, existing = prepared(
                    self, args, kwargs
                )
                with _hidden_original(original_code):
                    result = await original(*call_args, **call_kwargs)
                recorded(collector, existing)
                return result

        else:

            def run(self: Any, *args: Any, **kwargs: Any) -> Any:
                collector, call_args, call_kwargs, existing = prepared(
                    self, args, kwargs
                )
                with _hidden_original(original_code):
                    result = original(*call_args, **call_kwargs)
                recorded(collector, existing)
                return result

        return _renamed_run(run, method_name, span_name)

    def _integration_span(
        self,
        trace_function_key: str,
        *,
        name: str | None = None,
        type: SpanType = "custom",
        capture_when: CaptureWhen = "always",
        mock_on_replay: bool | None = None,
        finalize: Callable[[Any], Any] | None = None,
        instrumentation: SpanInstrumentation | None = None,
        framework_parent_span_id: str | None = None,
        keeps_own_key: bool = False,
        placeholder_when_unrecorded: Callable[[], Any] | None = None,
        runs_when_unrecorded: bool = False,
        tool_fallback: ToolFallback | None = None,
        match_arguments: bool = False,
        nests_as_own_trace: bool = False,
        own_trace: bool = True,
        waits_for_simulation_plan: bool = True,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        span_type = type

        def decorator(fn: Callable[P, T]) -> Callable[P, T]:
            def spanned_as(
                key: str, surface: CaptureSurface | None, span_name: str | None
            ) -> Callable[P, T]:
                return self._span_impl(
                    key,
                    name=span_name,
                    type=span_type,
                    capture_when=capture_when,
                    mock_on_replay=bool(mock_on_replay),
                    finalize=finalize,
                    surface=surface,
                    instrumentation=instrumentation,
                    framework_parent_span_id=framework_parent_span_id,
                    placeholder_when_unrecorded=placeholder_when_unrecorded,
                    runs_when_unrecorded=runs_when_unrecorded,
                    tool_fallback=tool_fallback,
                    match_arguments=match_arguments,
                    waits_for_simulation_plan=waits_for_simulation_plan,
                )(fn)

            spanned_by_surface = {
                surface: spanned_as(trace_function_key, surface, name)
                for surface in ("opt-in", "opt-out", "either", None)
            }
            spanned = spanned_by_surface["opt-in"]
            under_enclosing_key: dict[
                tuple[str, CaptureSurface | None], Callable[P, T]
            ] = {}

            def as_recorded_in_enclosing_trace(
                surface: CaptureSurface | None,
            ) -> Callable[P, T] | None:
                stack = _get_span_stack()
                if not nests_as_own_trace or not subtree.SUPPORTED or not stack:
                    return None
                enclosing = _active_trace_function_key() or stack[-1].get(
                    "traceFunctionKey"
                )
                if not enclosing or enclosing == trace_function_key:
                    return None
                if (enclosing, surface) not in under_enclosing_key:
                    under_enclosing_key[enclosing, surface] = spanned_as(
                        enclosing, surface, name or trace_function_key
                    )
                return under_enclosing_key[enclosing, surface]

            def spanned_under_enclosing_surface(*args: P.args, **kwargs: P.kwargs) -> T:
                surface = (
                    _enclosing_surface()
                    if _get_span_stack()
                    else ("either" if nests_as_own_trace else "opt-in")
                )
                if surface != "opt-out":
                    recorded_as = as_recorded_in_enclosing_trace(surface)
                    if recorded_as is not None:
                        return recorded_as(*args, **kwargs)
                return spanned_by_surface[surface](*args, **kwargs)

            configured = self._subtree_node_wrapper(
                fn,
                name=name,
                span_type=span_type,
                capture=True,
                experiment_id=None,
                mock_on_replay=mock_on_replay,
                finalize=finalize,
                without_session=spanned_under_enclosing_surface,
                guard_without_session=False,
                instrumentation=instrumentation,
                own_trace_function_key=trace_function_key if keeps_own_key else None,
                placeholder_when_unrecorded=placeholder_when_unrecorded,
                runs_when_unrecorded=runs_when_unrecorded,
                tool_fallback=tool_fallback,
                match_arguments=match_arguments,
            )
            configured._bitfab_wrapped = True  # type: ignore[attr-defined]
            configured._bitfab_options = spanned._bitfab_options  # type: ignore[attr-defined]
            configured._bitfab_trace_function_key = trace_function_key  # type: ignore[attr-defined]
            if not nests_as_own_trace or not own_trace:
                return configured
            nested = self._nested_integration_root(
                trace_function_key,
                fn,
                configured,
                name=name,
                span_type=span_type,
                capture_when=capture_when,
                mock_on_replay=bool(mock_on_replay),
                finalize=finalize,
                instrumentation=instrumentation,
                waits_for_simulation_plan=waits_for_simulation_plan,
            )
            nested._bitfab_wrapped = True  # type: ignore[attr-defined]
            nested._bitfab_options = spanned._bitfab_options  # type: ignore[attr-defined]
            nested._bitfab_trace_function_key = trace_function_key  # type: ignore[attr-defined]
            return nested

        return decorator

    def _code_free_session(
        self,
        trace_function_key: str,
        trace_id: str,
        root_span_id: str,
        root_span_context: Any = None,
    ) -> subtree.Session:
        def emit(own_trace_function_key: str | None = None, **kwargs: Any) -> None:
            self._emit_subtree_span(
                own_trace_function_key or trace_function_key, trace_id, **kwargs
            )

        return subtree.Session(
            trace_id=trace_id,
            root_span_id=root_span_id,
            label=trace_function_key,
            emit=emit,
            now=now_iso_timestamp,
            roots=(),
            root_span_context=root_span_context,
            owner=self,
        )

    def _nests_as_own_trace(self, trace_function_key: str) -> bool:
        return (
            subtree.SUPPORTED
            and bool(_get_span_stack())
            and _active_trace_function_key() != trace_function_key
            and not _in_replay_item()
            and not _in_seed_scope()
        )

    def _enclosing_trace_session(self) -> subtree.Session | None:
        stack = _get_span_stack()
        innermost = stack[-1]
        session = subtree.current_session()
        if session is not None and session.trace_id == innermost["traceId"]:
            return None
        return self._code_free_session(
            _active_trace_function_key() or innermost.get("traceFunctionKey", ""),
            innermost["traceId"],
            innermost["spanId"],
        )

    def _nested_integration_root(
        self,
        trace_function_key: str,
        fn: Callable[P, T],
        joined: Callable[P, T],
        *,
        name: str | None,
        span_type: SpanType,
        capture_when: CaptureWhen,
        mock_on_replay: bool,
        finalize: Callable[[Any], Any] | None,
        instrumentation: SpanInstrumentation | None,
        waits_for_simulation_plan: bool,
    ) -> Callable[P, T]:
        def own_session() -> subtree.Session | None:
            current = get_current_span()
            context = getattr(current, "_context", None)
            if context is None:
                return None
            return self._code_free_session(
                trace_function_key, context["traceId"], context["spanId"], context
            )

        if inspect.iscoroutinefunction(fn):

            @functools.wraps(fn)
            async def body(*args: P.args, **kwargs: P.kwargs) -> Any:
                with subtree.begin(own_session()):
                    return await fn(*args, **kwargs)

        else:

            @functools.wraps(fn)
            def body(*args: P.args, **kwargs: P.kwargs) -> Any:  # type: ignore[misc]
                with subtree.begin(own_session()):
                    return fn(*args, **kwargs)

        rooted = self._span_impl(
            trace_function_key,
            name=name or trace_function_key,
            type=span_type,
            capture_when=capture_when,
            mock_on_replay=mock_on_replay,
            finalize=finalize,
            surface="opt-out",
            mirror_in_enclosing_traces=True,
            instrumentation=instrumentation,
            waits_for_simulation_plan=waits_for_simulation_plan,
        )(body)

        def scope() -> Any:
            keys = tuple(_running_trace_function_keys(_get_span_stack()))
            stack = contextlib.ExitStack()
            stack.enter_context(
                subtree.begin(self._enclosing_trace_session(), finish_on_exit=False)
            )
            stack.enter_context(_trace_root_scope(([], keys)))
            return stack

        if inspect.iscoroutinefunction(fn):

            @functools.wraps(fn)
            async def nested(*args: P.args, **kwargs: P.kwargs) -> Any:
                if not self._nests_as_own_trace(trace_function_key):
                    return await joined(*args, **kwargs)  # type: ignore[misc]
                with scope():
                    return await rooted(*args, **kwargs)

        else:

            @functools.wraps(fn)
            def nested(*args: P.args, **kwargs: P.kwargs) -> Any:  # type: ignore[misc]
                if not self._nests_as_own_trace(trace_function_key):
                    return joined(*args, **kwargs)
                with scope():
                    return rooted(*args, **kwargs)

        return nested  # type: ignore[return-value]

    def _subtree_node_wrapper(
        self,
        fn: Callable[P, T],
        *,
        name: str | None,
        span_type: SpanType,
        capture: bool,
        experiment_id: str | None,
        mock_on_replay: bool | None,
        finalize: Callable[[Any], Any] | None,
        without_session: Callable[..., Any],
        guard_without_session: bool,
        replay_reusable: bool = False,
        instrumentation: SpanInstrumentation | None = None,
        variant: str | Callable[..., str | None] | None = None,
        runs_as_trace_root: bool = False,
        owns_llm_call: bool = False,
        own_trace_function_key: str | None = None,
        placeholder_when_unrecorded: Callable[[], Any] | None = None,
        runs_when_unrecorded: bool = False,
        tool_fallback: ToolFallback | None = None,
        match_arguments: bool = False,
    ) -> Callable[P, T]:
        code = getattr(fn, "__code__", None)
        node_span_name = name or _function_span_name(fn)
        is_async = inspect.iscoroutinefunction(fn)
        is_async_gen = inspect.isasyncgenfunction(fn)
        traced_by_policy: dict[tuple[str, bool], Callable[..., Any]] = {}
        traced_by_policy_lock = threading.Lock()

        def captures_node(session: subtree.Session) -> bool:
            return capture and (code is None or code.co_name not in session.exclude)

        def align_span_parent(session: subtree.Session) -> Any:
            parent_span_id = subtree.current_parent_span_id(session)
            stack = _get_span_stack()
            if parent_span_id is None or (
                stack and stack[-1]["spanId"] == parent_span_id
            ):
                return None
            executing_thread = threading.current_thread()
            parent_context: SpanContext = {
                "traceId": session.trace_id,
                "spanId": parent_span_id,
                "threadId": executing_thread.ident or 0,
                "surface": "opt-out",
            }
            variant_chain = stack[-1].get("variantChain") if stack else None
            if variant_chain:
                parent_context["variantChain"] = variant_chain
            return _span_stack.set([*stack, parent_context])

        def resolve_variant(args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
            if not callable(variant):
                return _node_variant.set((fn, variant))
            try:
                with subtree.uncaptured():
                    resolved = variant(*args, **kwargs)
            except Exception as error:
                warn_once(
                    f"node-variant-raised:{node_span_name}",
                    f"the variant function for node '{node_span_name}' raised "
                    f"({_safe_type_name(error)}: {error}); those calls record no "
                    "variant. Your function still runs normally.",
                )
                return _node_variant.set(None)
            if resolved is not None and not (isinstance(resolved, str) and resolved):
                warn_once(
                    f"node-variant-invalid:{node_span_name}",
                    f"the variant function for node '{node_span_name}' returned "
                    f"{_safe_type_name(resolved)} {resolved!r}; a variant must be a "
                    "non-empty string or None, so those calls record no variant.",
                )
                return _node_variant.set(None)
            return _node_variant.set((fn, resolved))

        def guard_outside_trace() -> None:
            if guard_without_session and _enclosing_surface() == "opt-in":
                raise _mixed_tracing_error("node", "span")

        def owned_llm_call() -> Any:
            if owns_llm_call:
                return node_owns_next_call()
            return contextlib.nullcontext()

        def omitted_llm_call() -> Any:
            if owns_llm_call:
                return node_owns_next_call(record=False)
            return contextlib.nullcontext()

        def reset_span_parent(token: Any) -> None:
            if token is not None:
                _span_stack.reset(token)

        def build_traced(session: subtree.Session) -> Callable[..., Any]:
            resolved_mock_on_replay = (
                mock_on_replay
                if mock_on_replay is not None
                else session.mock_on_replay_default
            )
            policy_key = (session.label, resolved_mock_on_replay)
            existing = traced_by_policy.get(policy_key)
            if existing is not None:
                return existing
            with traced_by_policy_lock:
                existing = traced_by_policy.get(policy_key)
                if existing is not None:
                    return existing

                traced = self._span_impl(
                    own_trace_function_key or session.label,
                    name=name,
                    type=span_type,
                    capture_when="nested",
                    experiment_id=experiment_id,
                    mock_on_replay=resolved_mock_on_replay,
                    replay_reusable=replay_reusable,
                    finalize=finalize,
                    surface="opt-out",
                    mirror_in_enclosing_traces=True,
                    instrumentation=instrumentation,
                    owns_llm_call=owns_llm_call,
                    owns_trace_function_key=own_trace_function_key is not None,
                    placeholder_when_unrecorded=placeholder_when_unrecorded,
                    runs_when_unrecorded=runs_when_unrecorded,
                    tool_fallback=tool_fallback,
                    match_arguments=match_arguments,
                )(fn)
                traced_by_policy[policy_key] = traced
                return traced

        if is_async_gen:

            @functools.wraps(fn)
            async def async_gen_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
                session = subtree.current_session()
                if session is None:
                    guard_outside_trace()
                    async for value in without_session(*args, **kwargs):
                        yield value
                    return
                if runs_as_trace_root:
                    async for value in fn(*args, **kwargs):
                        yield value
                    return
                if not captures_node(session):
                    with subtree.suppressed_node(code, session, all_sessions=True):
                        async for value in fn(*args, **kwargs):
                            yield value
                    return
                token = align_span_parent(session)
                variant_token = resolve_variant(args, kwargs)
                try:
                    async for value in build_traced(session)(*args, **kwargs):
                        yield value
                finally:
                    with contextlib.suppress(ValueError):
                        _node_variant.reset(variant_token)
                    reset_span_parent(token)

            return async_gen_wrapper  # type: ignore[return-value]
        if is_async:

            @functools.wraps(fn)
            async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
                session = subtree.current_session()
                if session is None:
                    guard_outside_trace()
                    return await without_session(*args, **kwargs)
                if runs_as_trace_root:
                    return await fn(*args, **kwargs)
                if not captures_node(session):
                    with (
                        subtree.suppressed_node(code, session, all_sessions=True),
                        omitted_llm_call(),
                    ):
                        return await fn(*args, **kwargs)
                token = align_span_parent(session)
                variant_token = resolve_variant(args, kwargs)
                try:
                    with owned_llm_call():
                        return await build_traced(session)(*args, **kwargs)
                finally:
                    _node_variant.reset(variant_token)
                    reset_span_parent(token)

            return async_wrapper  # type: ignore[return-value]

        @functools.wraps(fn)
        def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            session = subtree.current_session()
            if session is None:
                guard_outside_trace()
                return without_session(*args, **kwargs)
            if runs_as_trace_root:
                return fn(*args, **kwargs)
            if not captures_node(session):
                with (
                    subtree.suppressed_node(code, session, all_sessions=True),
                    omitted_llm_call(),
                ):
                    return fn(*args, **kwargs)
            token = align_span_parent(session)
            variant_token = resolve_variant(args, kwargs)
            try:
                with owned_llm_call():
                    return build_traced(session)(*args, **kwargs)
            finally:
                _node_variant.reset(variant_token)
                reset_span_parent(token)

        return sync_wrapper

    def _emit_subtree_span(
        self,
        trace_function_key: str,
        trace_id: str,
        *,
        span_id: str,
        parent_span_id: str,
        span_name: str,
        inputs: dict[str, Any],
        result: Any,
        error: str | None,
        started_at: str,
        ended_at: str,
        nearest_captured_ancestor_span_id: str | None = None,
        function_id: str | None = None,
        function_file: str | None = None,
        function_line: int | None = None,
        nested_trace: TraceLink | None = None,
        span_type: SpanType = "function",
        experiment_id: str | None = None,
        variant: str | None = None,
        declared_node: bool = False,
        contexts: list[ContextEntry] | None = None,
        prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
        on_payload_bytes: Callable[[int], None] | None = None,
        shared_content: SharedSpanContent | None = None,
    ) -> None:
        try:
            self._send_span(
                trace_function_key=trace_function_key,
                trace_id=trace_id,
                span_id=span_id,
                parent_span_id=parent_span_id,
                raw_args=(),
                raw_kwargs=inputs,
                result=result,
                error=error,
                started_at=started_at,
                ended_at=ended_at,
                function_name=span_name,
                span_name=span_name,
                span_type=span_type,
                function_id=function_id,
                function_file=function_file,
                function_line=function_line,
                nested_trace=nested_trace,
                experiment_id=experiment_id,
                instrumentation="trace",
                variant=variant,
                declared_node=declared_node,
                nearest_captured_ancestor_span_id=nearest_captured_ancestor_span_id,
                contexts=contexts,
                prompt=prompt,
                metadata=metadata,
                on_payload_bytes=on_payload_bytes,
                shared_content=shared_content,
            )
        except Exception as error:
            warn_once(
                f"span-send-failed:{span_name}",
                f"span '{span_name}' was not sent ({_safe_type_name(error)}: {error}); its child spans will appear without a parent",
            )

    def trace(
        self,
        trace_function_key: str,
        *,
        name: str | None = None,
        type: SpanType = "custom",
        mock_on_replay_default: bool = False,
        max_captured_subtree_spans: int | None = None,
        max_payload_bytes_per_function: int | None = None,
        exclude: Collection[str] = (),
        include_wrappers: bool = False,
        include_packages: Collection[str] = (),
        max_depth: int | None = None,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        """Records a root span AND a span for every first-party function
        called beneath it, at any depth, without wrapping them.

        The recommended way to instrument a workflow. Bitfab's own spans
        (sandboxed and recorded service calls, LLM calls, framework
        integrations) work beneath it as they do beneath :meth:`span`, which
        is deprecated.

        Example usage:
            ```python
            @client.trace("order-processing")
            def process_order(order_id: str) -> dict:
                items = load_items(order_id)  # span, not wrapped
                return summarize(items)  # span, not wrapped
            ```

        First-party means the package directory containing the decorated
        function. Standard library, site-packages, and Bitfab's own code never
        record spans. Outside a traced call nothing is captured, so untraced
        code paths are unaffected.

        ``trace`` and :meth:`node` are the opt-out tracing surface: everything
        beneath the root is recorded unless excluded. :meth:`span` is the
        opt-in surface. The two are never mixed in one call stack: a ``trace``
        root entered beneath an active ``span`` raises
        :class:`MixedTracingError`, and so does a ``span`` entered beneath a
        ``trace``. A nested ``trace`` root starts an independent trace while
        its full subtree is also recorded in each outer trace, with separate
        span IDs. Each outer trace's span for the nested root carries
        ``nested_trace_id``, ``nested_trace_function_key``, and
        ``nested_root_span_id``, and the nested root span carries
        ``enclosing_trace_id``, ``enclosing_trace_function_key``, and
        ``enclosing_span_id``, so the two traces point at each other. Inside a
        scenario run or ``seed_trace`` a nested root starts no trace of its
        own: the item's trace records it as an ordinary descendant.
        Async-generator capture is released between yielded items.

        Only functions the author wrote are recorded. Lambdas and generator
        expressions are skipped (a lambda in ``map`` runs once per element, so
        recording it would turn one call into thousands of spans), as are
        decorator wrappers, which otherwise add a span per decorator between a
        caller and the function it meant to call.

        Use :meth:`node` on a discovered function that needs a custom name,
        type, finalizer, capture decision, or mocking policy. The node
        configuration is consumed only by this enclosing trace and never
        creates a span by itself.

        Requires Python 3.12+ (``sys.monitoring``). On older versions the root
        span is still recorded, exactly as ``span`` would, and a one-time
        warning explains that descendants were skipped.

        Args:
            trace_function_key: Identifier grouping spans, as in ``span``.
            name: Root span name. Defaults to the function name.
            type: Root span type. Descendant spans are typed ``"function"``.
            mock_on_replay_default: Mocking default for configured
                descendants. When True, configured nodes are mocked by the
                default ``mock="marked"`` strategy unless they explicitly set
                ``mock_on_replay=False``. Automatically discovered unconfigured
                descendants are not mocking boundaries.
            max_captured_subtree_spans: Cap on discovered calls sent with
                their inputs and outputs (default 500), so a hot loop cannot
                produce an unbounded trace. It does not count declared nodes,
                nested trace roots, framework integration spans, or spans the
                loaded sim plan turned capture off for, so those keep recording
                past it. Spans sent without inputs and outputs only because the
                sim plan could not be read still count toward it. Past it,
                further discovered calls with capture on record nothing.
                LLM calls (BAML, Jev, and the provider client calls ``trace()``
                records) never count and keep recording past it, so the
                trace's token usage and cost stay complete. Resolved from this
                argument, then
                ``Bitfab(max_captured_subtree_spans=...)``, then
                ``BITFAB_MAX_CAPTURED_SUBTREE_SPANS``, then 500.
            max_payload_bytes_per_function: Maximum serialized bytes of
                inputs and outputs that one discovered function may record
                within a single call of the root (default 250,000,000). Once a
                function has recorded this much, its later calls beneath that
                root call are not recorded, so a helper called in a loop with a
                large argument cannot fill memory. Only calls that count toward
                ``max_captured_subtree_spans`` count here: declared nodes, LLM
                calls, nested trace roots, framework integration spans, and
                spans the loaded sim plan turned capture off for keep
                recording past it.
            exclude: Function names never recorded as descendant spans.
            include_wrappers: Record decorator wrappers too. Off by default; a
                wrapper is identified by taking only ``*args, **kwargs``.
            include_packages: Installed packages whose calls are recorded
                beneath this root like first-party calls, by import name
                (``"stripe"``) or distribution name
                (``"google-cloud-storage"``). Added to
                ``Bitfab(include_packages=...)``. Only the package's own code
                is recorded; the packages it depends on stay skipped unless
                named too. Its calls count toward
                ``max_captured_subtree_spans`` and
                ``max_payload_bytes_per_function``, and ``exclude`` and nodes
                with capture off still omit them. A name that is not installed,
                or is part of the standard library, warns once and is ignored.
            max_depth: Deprecated and ignored. Discovery has no depth limit;
                bound a trace with ``max_captured_subtree_spans`` instead.
                Passing it raises a ``DeprecationWarning``, and it will be
                removed in the next minor release.

        Returns:
            A decorator wrapping a function to trace it and its call subtree.

        Raises:
            MixedTracingError: If the root runs beneath an active ``span``.
            ValueError: If ``include_packages`` names a Bitfab package.
            TypeError: If ``include_packages`` is a single string.
        """
        if max_depth is not None:
            _warn_max_depth_removed()
        span_type = type
        excluded = frozenset(exclude)
        libraries = tuple(
            dict.fromkeys(
                (*self._include_packages, *subtree.library_names(include_packages))
            )
        )
        library_prefixes = subtree.library_prefixes(libraries)
        self._simulation_plan.refresh()

        def decorator(fn: Callable[P, T]) -> Callable[P, T]:
            baml_auto_trace.install_import_hook()
            jev.install_import_hook()
            provider_calls.install_import_hook(self._patched_integrations)
            body = _without_node_settings(fn)
            roots = subtree.roots_for(body)
            code = getattr(body, "__code__", None)

            if not subtree.SUPPORTED:
                warn_once(
                    "subtree-requires-3-12",
                    "client.trace() records the call subtree only on Python 3.12+ "
                    f"(running {sys.version_info.major}.{sys.version_info.minor}); "
                    "the decorated function still records its own span.",
                )

            def build() -> subtree.Session | None:
                baml_auto_trace.instrument_loaded_clients()
                jev.instrument_loaded_clients()
                provider_calls.instrument_loaded_clients()
                current = get_current_span()
                trace_id = getattr(current, "trace_id", None)
                span_id = getattr(current, "id", None)
                if not trace_id or not span_id:
                    return None

                def emit(
                    own_trace_function_key: str | None = None, **kwargs: Any
                ) -> None:
                    self._emit_subtree_span(
                        own_trace_function_key or trace_function_key,
                        trace_id,
                        **kwargs,
                    )

                return subtree.Session(
                    trace_id=trace_id,
                    root_span_id=span_id,
                    label=trace_function_key,
                    emit=emit,
                    now=now_iso_timestamp,
                    roots=roots,
                    libraries=library_prefixes,
                    max_captured_subtree_spans=self._resolve_max_captured_subtree_spans(
                        max_captured_subtree_spans
                    ),
                    max_payload_bytes_per_function=(
                        subtree.DEFAULT_MAX_PAYLOAD_BYTES_PER_FUNCTION
                        if max_payload_bytes_per_function is None
                        else max_payload_bytes_per_function
                    ),
                    content_off=functools.partial(
                        self._simulation_plan.skips_content, trace_function_key
                    ),
                    exclude=excluded,
                    include_wrappers=include_wrappers,
                    mock_on_replay_default=mock_on_replay_default,
                    root_code=code,
                    root_span_context=getattr(current, "_context", None),
                    owner=self,
                    link_pending=True,
                )

            if inspect.isasyncgenfunction(fn):

                @functools.wraps(fn)
                async def inner(*args: P.args, **kwargs: P.kwargs) -> Any:
                    session = build()
                    iterator = body(*args, **kwargs)
                    try:
                        while True:
                            with subtree.begin(session, code, finish_on_exit=False):
                                try:
                                    item = await iterator.__anext__()
                                except StopAsyncIteration:
                                    return
                            yield item
                    finally:
                        try:
                            with subtree.begin(session, code, finish_on_exit=False):
                                await iterator.aclose()
                        finally:
                            subtree.finish(session)

            elif inspect.iscoroutinefunction(fn):

                @functools.wraps(fn)
                async def inner(*args: P.args, **kwargs: P.kwargs) -> Any:  # type: ignore[misc]
                    with subtree.begin(build(), code):
                        return await body(*args, **kwargs)

            else:

                @functools.wraps(fn)
                def inner(*args: P.args, **kwargs: P.kwargs) -> Any:  # type: ignore[misc]
                    with subtree.begin(build(), code):
                        return body(*args, **kwargs)

            spanned = self._span_impl(
                trace_function_key,
                name=name or _function_span_name(fn),
                type=span_type,
                surface="opt-out",
            )(inner)

            def root_span_stack() -> tuple[list[SpanContext], tuple[str, ...]] | None:
                stack = _get_span_stack()
                enclosing = stack[-1].get("surface") if stack else None
                if enclosing == "opt-in":
                    raise _mixed_tracing_error("trace", "span")
                if enclosing is None:
                    return stack, _enclosing_trace_function_keys.get()
                if _in_replay_item() or _in_seed_scope():
                    return None
                return [], tuple(_running_trace_function_keys(stack))

            def enclosing_session() -> subtree.Session | None:
                if _enclosing_surface() != "either":
                    return None
                return self._enclosing_trace_session()

            def root_scope(
                root_stack: tuple[list[SpanContext], tuple[str, ...]],
                session: subtree.Session | None,
            ) -> Any:
                scope = contextlib.ExitStack()
                if not root_stack[0]:
                    scope.enter_context(subtree.begin(session, finish_on_exit=False))
                scope.enter_context(_trace_root_scope(root_stack))
                return scope

            if inspect.isasyncgenfunction(fn):

                @functools.wraps(spanned)
                async def detached(*args: P.args, **kwargs: P.kwargs) -> Any:
                    root_stack = root_span_stack()
                    session = enclosing_session()
                    if root_stack is None:
                        absorbed = body(*args, **kwargs)
                        try:
                            async for item in absorbed:
                                yield item
                        finally:
                            await absorbed.aclose()
                        return
                    iterator = spanned(*args, **kwargs)
                    try:
                        while True:
                            with root_scope(root_stack, session):
                                try:
                                    item = await iterator.__anext__()
                                except StopAsyncIteration:
                                    return
                            yield item
                    finally:
                        with root_scope(root_stack, session):
                            await iterator.aclose()

            elif inspect.iscoroutinefunction(fn):

                @functools.wraps(spanned)
                async def detached(*args: P.args, **kwargs: P.kwargs) -> Any:  # type: ignore[misc]
                    root_stack = root_span_stack()
                    session = enclosing_session()
                    if root_stack is None:
                        return await body(*args, **kwargs)
                    with root_scope(root_stack, session):
                        return await spanned(*args, **kwargs)

            else:

                @functools.wraps(spanned)
                def detached(*args: P.args, **kwargs: P.kwargs) -> Any:  # type: ignore[misc]
                    root_stack = root_span_stack()
                    session = enclosing_session()
                    if root_stack is None:
                        return body(*args, **kwargs)
                    with root_scope(root_stack, session):
                        return spanned(*args, **kwargs)

            _trace_root_wrappers.add(detached)
            return detached  # type: ignore[return-value]

        return decorator

    def wrap_baml(
        self,
        method_or_client: Any,
        method: Callable[..., Any] | None = None,
        *,
        on_collector: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a BAML client method to auto-extract prompt and LLM metadata.

        Creates a BAML Collector, calls the method through a tracked client,
        and automatically calls ``set_prompt()`` and ``add_context()`` on the
        current span with the rendered prompt and LLM metadata. When the
        provider charges for cache writes but its response could not be read
        (a stream from Amazon Bedrock, for example), the context entry also
        holds ``cacheWritesUnknown: True``, and Bitfab shows that call's cost
        as incomplete.

        Must be used inside a ``@span`` context so that ``get_current_span()``
        returns a real span handle.

        Pass ``on_collector`` to receive the BAML ``Collector`` after each
        invocation (for custom metadata extraction); the returned wrapper also
        exposes the most recent call's collector as a ``.collector`` attribute.
        If ``@boundaryml`` / ``baml-py`` is not installed, ``.collector`` is
        ``None`` and ``on_collector`` is not called.

        The BAML client can be provided in the constructor or passed explicitly::

            # Option 1: baml_client in constructor
            client = Bitfab(api_key="...", baml_client=b)


            @client.span("classify", type="llm")
            async def classify(text: str):
                return await client.wrap_baml(b.ClassifyText)(text=text)


            # Option 2: pass baml_client at call site
            client = Bitfab(api_key="...")


            @client.span("classify", type="llm")
            async def classify(text: str):
                return await client.wrap_baml(b, b.ClassifyText)(text=text)

        Args:
            method_or_client: Either a BAML method (uses constructor baml_client) or the BAML client instance
            method: The BAML method when the first argument is a client

        Returns:
            An async wrapper with the same signature that auto-instruments the call

        Raises:
            ValueError: If ``baml_client`` is not available (neither in constructor nor passed)
            ValueError: If the method has no ``__name__``
        """
        if method is not None:
            baml_client = method_or_client
            actual_method = method
        else:
            baml_client = self.baml_client
            actual_method = method_or_client
            if baml_client is None:
                raise ValueError(
                    "baml_client is required for wrap_baml. "
                    "Pass it in the Bitfab constructor or as the first argument."
                )

        method_name = getattr(actual_method, "__name__", None)
        if not method_name:
            raise ValueError(
                "wrap_baml requires a named function (e.g., b.ClassifyText)."
            )

        _load_baml_collector_class()  # warm cache

        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            collector_cls = _load_baml_collector_class()
            if collector_cls is None:
                # baml-py not available: call directly, no instrumentation.
                wrapper.collector = None
                return await getattr(baml_client, method_name)(*args, **kwargs)

            collector = collector_cls("bitfab-baml-tracing")
            tracked_client = baml_client.with_options(collector=collector)
            tracked_method = getattr(tracked_client, method_name)
            with baml_auto_trace.wrapper_call(collector) as call:
                result = await tracked_method(*args, **kwargs)

            wrapper.collector = collector
            if not call.recorded:
                _record_baml_collector(collector)

            if on_collector is not None:
                with contextlib.suppress(Exception):
                    on_collector(collector)

            return result

        functools.update_wrapper(wrapper, actual_method)
        wrapper.collector = None
        setattr(wrapper, baml_auto_trace.BAML_CALL_MARKER, True)
        return wrapper

    def wrap_jev(
        self,
        fn: Callable[..., Any],
        *,
        on_reply: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that calls Jev (TypeSafe's System One model) to
        record the reply's model, token usage, and duration.

        The wrapper opens no span of its own. Each call writes one context
        entry onto the span that is current when the call starts, so call it
        inside a ``span``, ``trace``, or ``node``. Outside any span it records
        nothing and returns the reply unchanged.

        Beneath a ``trace`` root, ``TypeSafeClient.system_one`` and
        ``AsyncTypeSafeClient.system_one`` calls are already recorded without
        this wrapper as their own ``llm`` span, and so is any first-party
        function or method named ``system_one`` whose reply has a ``model``
        and ``usage``. Wrapping such a call records nothing more. ``node`` on
        the wrapper configures that one span.

        Example::

            jev_client = TypeSafeClient()
            ask_jev = client.wrap_jev(jev_client.system_one)
            reply = ask_jev(state=state, questions=questions)

        Args:
            fn: A function, sync or async, that calls Jev and returns its
                reply (a ``SystemOneResponse``, or a dict with ``model`` and
                ``usage``).
            on_reply: Called with each reply after it is recorded. Errors it
                raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        method_name = getattr(fn, "__name__", None)
        if not method_name:
            raise ValueError(
                "wrap_jev requires a named function (e.g., jev_client.system_one)."
            )
        fn = jev.resolve_call_target(fn) or fn

        def finish(
            call: jev.WrapperCall, span: Any, reply: Any, started_at: float
        ) -> Any:
            if not call.recorded():
                jev.record_reply(span, reply, _elapsed_ms(started_at))
            if on_reply is not None:
                with contextlib.suppress(Exception):
                    on_reply(reply)
            return reply

        async def finish_awaited(
            awaitable: Awaitable[Any], span: Any, started_at: float
        ) -> Any:
            with jev.wrapper_call() as call:
                reply = await awaitable
            return finish(call, span, reply, started_at)

        if inspect.iscoroutinefunction(fn):

            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                span = get_current_span()
                started_at = time.monotonic()
                with jev.wrapper_call() as call:
                    reply = await fn(*args, **kwargs)
                return finish(call, span, reply, started_at)

            wrapper: Callable[..., Any] = async_wrapper
        else:

            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                span = get_current_span()
                started_at = time.monotonic()
                with jev.wrapper_call() as call:
                    reply = fn(*args, **kwargs)
                if inspect.isawaitable(reply):
                    return finish_awaited(reply, span, started_at)
                return finish(call, span, reply, started_at)

            wrapper = sync_wrapper

        functools.update_wrapper(wrapper, fn)
        setattr(wrapper, jev.JEV_CALL_MARKER, True)
        return wrapper

    def wrap_openrouter(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a chat completion to OpenRouter to
        record the call's prompt, model, token usage, the cost OpenRouter
        reports, and duration.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the completion unchanged. The request's ``messages`` (passed
        as keyword arguments, or as a dict in the first argument) become the
        span's prompt, and one context entry holds ``provider``
        (``"openrouter"``), ``model`` (the model OpenRouter routed to),
        ``upstreamProvider``, ``inputTokens``, ``outputTokens``,
        ``cachedInputTokens``, ``reasoningTokens``, ``costUsd`` (OpenRouter's
        ``usage.cost``), and ``durationMs``. Fields the response omits are
        left out.

        Beneath a ``trace`` root, ``chat.completions.create`` calls on an
        ``openai`` client whose base URL is ``openrouter.ai`` are already
        recorded without this wrapper as their own ``llm`` span named
        ``Completions.create`` (or ``AsyncCompletions.create``), and calls on
        any other base URL are recorded the same way with ``provider``
        ``"openai"`` (see ``wrap_openai_chat``). Wrapping such a call records
        nothing more, and ``node`` on the wrapper configures that one span. A
        call the OpenAI Agents SDK or LangChain integration is already
        recording is not recorded a second time. Beneath a root,
        streamed calls (``stream=True``) are recorded too, when the stream
        finishes or is closed; the wrapper itself does not record a stream.

        Example::

            llm = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
            complete = client.wrap_openrouter(llm.chat.completions.create)
            response = complete(
                model="anthropic/claude-sonnet-4.5",
                messages=[{"role": "user", "content": text}],
            )

        Args:
            fn: A function, sync or async, that sends the request and returns
                the chat completion.
            on_response: Called with each chat completion after it is
                recorded. Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.OPENROUTER,),
            fn,
            on_response=on_response,
            example="llm.chat.completions.create",
            method="wrap_openrouter",
        )

    def wrap_anthropic(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a message to the Anthropic API to record
        the call's prompt, model, token usage, and duration. Bitfab works out
        the cost from the model and token counts.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the message unchanged. The request's ``system`` and
        ``messages`` become the span's prompt, and one context entry holds
        ``provider`` (``"anthropic"``), ``model``, ``inputTokens`` (every
        prompt token, cache reads and cache writes included),
        ``cachedInputTokens`` (cache reads), ``cacheWriteInputTokens``
        (cache writes), ``cacheWriteExtendedInputTokens`` (the part of those kept
        for one hour), ``outputTokens``, and ``durationMs``. Fields the
        response omits are left out.

        Beneath a ``trace`` root, ``messages.create`` calls on an
        ``anthropic`` client are already recorded without this wrapper as
        their own ``llm`` span named ``Messages.create`` (or
        ``AsyncMessages.create``). Wrapping such a call records nothing more,
        and ``node`` on the wrapper configures that one span. A call the
        OpenAI Agents SDK or LangChain integration is already recording is
        not recorded a second time. Beneath a root, streamed calls
        (``stream=True`` or ``messages.stream``) are recorded too, when the
        stream finishes or is closed; the wrapper itself does not record a
        stream.

        Example::

            anthropic = Anthropic()
            send = client.wrap_anthropic(anthropic.messages.create)
            message = send(
                model="claude-sonnet-4-5",
                max_tokens=1024,
                messages=[{"role": "user", "content": text}],
            )

        Args:
            fn: A function, sync or async, that sends the request and returns
                the message.
            on_response: Called with each message after it is recorded.
                Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.ANTHROPIC,),
            fn,
            on_response=on_response,
            example="anthropic.messages.create",
            method="wrap_anthropic",
        )

    def wrap_openai_responses(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a request to the OpenAI Responses API to
        record the call's prompt, model, token usage, and duration. Bitfab
        works out the cost from the model and token counts.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the response unchanged. The request's ``instructions`` and
        ``input`` become the span's prompt, and one context entry holds
        ``provider`` (``"openai"``), ``model``, ``inputTokens``,
        ``outputTokens``, ``cachedInputTokens``, ``cacheWriteInputTokens``,
        ``cacheWriteExtendedInputTokens``, ``reasoningTokens``,
        ``costUsd`` (only when the response reports one), and ``durationMs``.
        Fields the response omits are left out.

        Beneath a ``trace`` root, ``responses.create`` calls on an ``openai``
        client are already recorded without this wrapper as their own ``llm``
        span named ``Responses.create`` (or ``AsyncResponses.create``).
        Wrapping such a call records nothing more, and ``node`` on the wrapper
        configures that one span. A call the OpenAI Agents SDK or LangChain
        integration is already recording is not recorded a second time.
        Beneath a root, streamed calls (``stream=True``) are recorded too,
        when the stream finishes or is closed; the wrapper itself does not
        record a stream.

        Example::

            llm = OpenAI()
            respond = client.wrap_openai_responses(llm.responses.create)
            response = respond(model="gpt-5", input=text)

        Args:
            fn: A function, sync or async, that sends the request and returns
                the response.
            on_response: Called with each response after it is recorded.
                Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.OPENAI_RESPONSES,),
            fn,
            on_response=on_response,
            example="llm.responses.create",
            method="wrap_openai_responses",
        )

    def wrap_openai_chat(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a chat completion to the OpenAI API to
        record the call's prompt, model, token usage, and duration. Bitfab
        works out the cost from the model and token counts.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the completion unchanged. The request's ``messages`` become
        the span's prompt, and one context entry holds ``provider``
        (``"openai"``), ``model``, ``inputTokens``, ``outputTokens``,
        ``cachedInputTokens``, ``cacheWriteInputTokens``,
        ``reasoningTokens``, ``costUsd`` (only when the
        response reports one), and ``durationMs``. Fields the response omits
        are left out. When ``fn`` is the client's own bound method, a client
        pointed at OpenRouter is recorded with ``provider`` ``"openrouter"``
        and ``upstreamProvider``, the same as ``wrap_openrouter``.

        Beneath a ``trace`` root, ``chat.completions.create`` and
        ``chat.completions.parse`` calls on an ``openai`` client are already
        recorded without this wrapper as their own ``llm`` span named
        ``Completions.create`` or ``Completions.parse`` (``AsyncCompletions``
        for the async client). Wrapping such a call records nothing more, and
        ``node`` on the wrapper configures that one span. A call the OpenAI
        Agents SDK or LangChain integration is already recording is not
        recorded a second time. Beneath a root, streamed calls
        (``stream=True``) are recorded too, when the stream finishes or is
        closed; the wrapper itself does not record a stream.

        Example::

            llm = OpenAI()
            complete = client.wrap_openai_chat(llm.chat.completions.create)
            response = complete(
                model="gpt-4o",
                messages=[{"role": "user", "content": text}],
            )

        Args:
            fn: A function, sync or async, that sends the request and returns
                the chat completion.
            on_response: Called with each chat completion after it is
                recorded. Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.OPENROUTER, provider_calls.OPENAI_CHAT),
            fn,
            on_response=on_response,
            example="llm.chat.completions.create",
            method="wrap_openai_chat",
        )

    def wrap_openai_embeddings(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends an embeddings request to the OpenAI API
        to record the call's model, token usage, and duration. Bitfab works
        out the cost from the model and token counts.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the response unchanged. The request's ``input`` becomes the
        span's prompt, and one context entry holds ``provider``
        (``"openai"``, or ``"openrouter"`` when ``fn`` is the bound method of
        a client pointed at OpenRouter), ``model``, ``upstreamProvider`` (for an OpenRouter call),
        ``inputTokens``, ``outputTokens`` (always ``0``), ``costUsd`` (only
        when the response reports one), and ``durationMs``. Fields the
        response omits are left out.

        Beneath a ``trace`` root, ``embeddings.create`` calls on an ``openai``
        client are already recorded without this wrapper as their own ``llm``
        span named ``Embeddings.create`` (or ``AsyncEmbeddings.create``).
        Wrapping such a call records nothing more, and ``node`` on the wrapper
        configures that one span. A call the OpenAI Agents SDK or LangChain
        integration is already recording is not recorded a second time.

        Example::

            llm = OpenAI()
            embed = client.wrap_openai_embeddings(llm.embeddings.create)
            response = embed(model="text-embedding-3-small", input=text)

        Args:
            fn: A function, sync or async, that sends the request and returns
                the embeddings response.
            on_response: Called with each response after it is recorded.
                Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.OPENROUTER_EMBEDDINGS, provider_calls.OPENAI_EMBEDDINGS),
            fn,
            on_response=on_response,
            example="llm.embeddings.create",
            method="wrap_openai_embeddings",
        )

    def wrap_openai_transcriptions(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends audio to the OpenAI transcriptions API to
        record the call's model, usage, and duration.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the transcription unchanged. The request's ``prompt``, when
        given, becomes the span's prompt, and one context entry holds
        ``provider`` (``"openai"``), ``model``, ``inputTokens`` and
        ``outputTokens`` (for models billed by token, such as
        ``gpt-4o-transcribe``), ``audioSeconds`` (for models billed by
        duration, such as ``whisper-1``), and ``durationMs``. Fields the
        response omits are left out. Bitfab works out the cost of
        token-billed models from the model and token counts, and of
        duration-billed models from the audio seconds.

        Beneath a ``trace`` root, ``audio.transcriptions.create`` calls on an
        ``openai`` client are already recorded without this wrapper as their
        own ``llm`` span named ``Transcriptions.create`` (or
        ``AsyncTranscriptions.create``). Wrapping such a call records nothing
        more, and ``node`` on the wrapper configures that one span. Beneath a
        root, streamed calls (``stream=True``) are recorded too, when the
        stream finishes or is closed; the wrapper itself does not record a
        stream.

        Example::

            llm = OpenAI()
            transcribe = client.wrap_openai_transcriptions(
                llm.audio.transcriptions.create
            )
            transcription = transcribe(model="gpt-4o-transcribe", file=audio)

        Args:
            fn: A function, sync or async, that sends the request and returns
                the transcription.
            on_response: Called with each transcription after it is recorded.
                Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.OPENAI_TRANSCRIPTIONS,),
            fn,
            on_response=on_response,
            example="llm.audio.transcriptions.create",
            method="wrap_openai_transcriptions",
        )

    def wrap_gemini(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a ``generate_content`` request to Gemini
        through the ``google-genai`` client to record the call's prompt,
        model, token usage, and duration. Bitfab works out the cost from the
        model and token counts.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the response unchanged. The request's ``contents`` and
        ``config.system_instruction`` become the span's prompt, and one
        context entry holds ``provider`` (``"gemini"``), ``model``,
        ``inputTokens`` (prompt and tool-use prompt tokens),
        ``outputTokens`` (response and thinking tokens),
        ``cachedInputTokens``, ``reasoningTokens`` (thinking tokens), and
        ``durationMs``. Fields the response omits are left out.

        Beneath a ``trace`` root, ``models.generate_content`` and
        ``models.generate_content_stream`` calls on a ``google-genai`` client
        are already recorded without this wrapper as their own ``llm`` span
        named ``Models.generate_content`` or ``Models.generate_content_stream``
        (``AsyncModels`` for ``client.aio``). Wrapping such a call records
        nothing more, and ``node`` on the wrapper configures that one span. A
        streamed call is recorded when the stream finishes or is closed; the
        wrapper itself does not record a stream.

        Example::

            genai_client = genai.Client()
            generate = client.wrap_gemini(genai_client.models.generate_content)
            response = generate(model="gemini-2.5-flash", contents=text)

        Args:
            fn: A function, sync or async, that sends the request and returns
                the response.
            on_response: Called with each response after it is recorded.
                Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.GEMINI,),
            fn,
            on_response=on_response,
            example="genai_client.models.generate_content",
            method="wrap_gemini",
        )

    def wrap_gemini_embeddings(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends an ``embed_content`` request through the
        ``google-genai`` client to record the call's input, model, token
        usage, and duration. Bitfab works out the cost from the model and
        token counts.

        The wrapper opens no span of its own. Each call writes onto the span
        that is current when the call starts, so call it inside a ``span``,
        ``trace``, or ``node``. Outside any span it records nothing and
        returns the response unchanged. The request's ``contents`` become the
        span's prompt, and one context entry holds ``provider``
        (``"gemini"``), ``model``, ``inputTokens`` (the sum of each
        embedding's ``statistics.token_count``), ``outputTokens`` (always 0),
        and ``durationMs``. Only Vertex AI returns ``statistics``; for
        the Gemini Developer API it is the response's
        ``usage_metadata.prompt_token_count``. A response with neither
        records no token counts and no cost.

        Beneath a ``trace`` root, ``models.embed_content`` calls on a
        ``google-genai`` client are already recorded without this wrapper as
        their own ``llm`` span named ``Models.embed_content``
        (``AsyncModels`` for ``client.aio``). Wrapping such a call records
        nothing more, and ``node`` on the wrapper configures that one span.

        Example::

            genai_client = genai.Client(
                vertexai=True, project=project, location=location
            )
            embed = client.wrap_gemini_embeddings(genai_client.models.embed_content)
            response = embed(model="text-embedding-005", contents=[text])

        Args:
            fn: A function, sync or async, that sends the request and returns
                the embedding response.
            on_response: Called with each response after it is recorded.
                Errors it raises are ignored.

        Returns:
            A wrapper with the same signature and name as ``fn``. A failed
            call raises its error unchanged and records nothing.

        Raises:
            ValueError: If ``fn`` has no ``__name__``.
        """
        return self._wrap_provider_call(
            (provider_calls.GEMINI_EMBEDDINGS,),
            fn,
            on_response=on_response,
            example="genai_client.models.embed_content",
            method="wrap_gemini_embeddings",
        )

    def _wrap_provider_call(
        self,
        calls: tuple[provider_calls.ProviderCall, ...],
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None,
        example: str,
        method: str,
    ) -> Callable[..., Any]:
        if not getattr(fn, "__name__", None):
            raise ValueError(f"{method} requires a named function (e.g., {example}).")
        call_type = provider_calls.call_for_function(calls, fn)
        fn = provider_calls.resolve_call_target(fn) or fn

        def finish(
            call: provider_calls.WrapperCall,
            span: Any,
            request: Any,
            response: Any,
            started_at: float,
            framework_owned: bool,
            body: Any = None,
        ) -> Any:
            if not framework_owned and not call.recorded():
                provider_calls.record_completion(
                    call_type,
                    span,
                    request,
                    response if body is None else body,
                    _elapsed_ms(started_at),
                )
            if on_response is not None:
                with contextlib.suppress(Exception):
                    on_response(response)
            return response

        async def finish_awaited(
            awaitable: Awaitable[Any],
            span: Any,
            request: Any,
            started_at: float,
            framework_owned: bool,
        ) -> Any:
            with provider_calls.wrapper_call() as call:
                response = await awaitable
            body = await provider_calls.parsed_body_async(response)
            return finish(
                call, span, request, response, started_at, framework_owned, body
            )

        if inspect.iscoroutinefunction(fn):

            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                span = get_current_span()
                framework_owned = provider_calls.framework_records_call()
                started_at = time.monotonic()
                with provider_calls.wrapper_call() as call:
                    response = await fn(*args, **kwargs)
                request = provider_calls.request_of(args, kwargs)
                body = await provider_calls.parsed_body_async(response)
                return finish(
                    call, span, request, response, started_at, framework_owned, body
                )

            wrapper: Callable[..., Any] = async_wrapper
        else:

            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                span = get_current_span()
                framework_owned = provider_calls.framework_records_call()
                started_at = time.monotonic()
                request = provider_calls.request_of(args, kwargs)
                with provider_calls.wrapper_call() as call:
                    response = fn(*args, **kwargs)
                if inspect.isawaitable(response):
                    return finish_awaited(
                        response, span, request, started_at, framework_owned
                    )
                return finish(
                    call, span, request, response, started_at, framework_owned
                )

            wrapper = sync_wrapper

        functools.update_wrapper(wrapper, fn)
        setattr(wrapper, provider_calls.CALL_MARKER, call_type)
        return wrapper

    def get_trace(self, trace_id: str) -> DetachedTrace:
        """Get a detached handle to a previously-created trace.

        Returns a handle that can be used to add context, merge metadata, or
        update the sessionId on a trace from a different process or thread
        than the one that created it. The handle is not tied to async
        context propagation.

        Raises ValueError if ``trace_id`` is not a valid Bitfab trace ID. The server returns
        404 if no trace exists with that id in the org; the failure is
        logged but not raised (fire-and-forget).

        Example::

            trace = client.get_trace(trace_id)
            trace.add_context({"refund_status": "approved"})
            trace.set_metadata({"region": "us-west"})

        Args:
            trace_id: The canonical Bitfab trace ID

        Returns:
            A DetachedTrace handle
        """
        _validate_trace_id(trace_id)
        return DetachedTrace(self, trace_id)

    def get_trace_span(
        self,
        trace_id: str,
        *,
        id: str | None = None,
        name: str | None = None,
        type: SpanType | None = None,
        occurrence: SpanOccurrence = "last",
    ) -> CapturedSpan | None:
        """Fetch one persisted span without loading the full trace.

        Pass ``id`` alone, or ``name`` and/or ``type``. Giving both a name
        and a type matches spans with that name and that type. ``type`` is one
        of ``"llm"``, ``"agent"``, ``"function"``, ``"guardrail"``,
        ``"handoff"``, or ``"custom"``. Name and type lookups return the last
        matching span by default; use ``"first"`` or a zero-based integer
        occurrence to select another match in the order the spans ran.
        """
        _validate_trace_id(trace_id)
        if (id is None) == (name is None and type is None):
            raise ValueError("Provide id, or name and/or type")
        if id is not None:
            _validate_span_id(id)
        if name is not None and (not isinstance(name, str) or not name):
            raise ValueError("name must be a non-empty string")
        if type is not None and type not in SPAN_TYPES:
            raise ValueError(f"type must be one of: {', '.join(SPAN_TYPES)}")
        if not (
            occurrence in ("first", "last")
            or (
                isinstance(occurrence, int)
                and not isinstance(occurrence, bool)
                and occurrence >= 0
            )
        ):
            raise ValueError(
                'occurrence must be "first", "last", or a non-negative integer'
            )

        result = self.http_client.get_trace_span(
            trace_id,
            id=id,
            name=name,
            type=type,
            occurrence=occurrence,
        )
        return cast(CapturedSpan | None, result)

    def get_span(self, span_id: str) -> CapturedSpan | None:
        if not isinstance(span_id, str) or not span_id.strip():
            raise ValueError("span_id must be a non-empty string")

        result = self.http_client.get_span(span_id)
        return cast(CapturedSpan | None, result)

    def get_function(self, trace_function_key: str) -> BitfabFunction:
        """Get a function wrapper for a specific trace function key.

        This provides a fluent API alternative to calling span directly,
        allowing you to bind the trace_function_key once and wrap multiple functions.

        Example usage:
            ```python
            client = Bitfab(api_key="your-api-key")

            order_func = client.get_function("order-processing")


            @order_func.span()
            def process_order(order_id: str):
                pass


            @order_func.span()
            def validate_order(order_id: str):
                pass
            ```

        Args:
            trace_function_key: A string identifier for grouping spans

        Returns:
            A BitfabFunction instance for wrapping functions
        """
        self._simulation_plan.refresh()
        return BitfabFunction(self, trace_function_key)

    def _serialize_inputs(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> list[Any]:
        """Serialize function inputs for span data."""
        serialized_args = [self._serialize_value(arg) for arg in args]
        if kwargs:
            serialized_args.append(
                {k: self._serialize_value(v) for k, v in kwargs.items()}
            )
        return serialized_args

    def _serialize_value(self, value: Any) -> Any:
        """Serialize a value for JSON storage (human-readable span input).

        Delegates to the shared ``to_json_safe`` so the recurse-the-dump logic
        lives in exactly one place (see bitfab/serialize.py)."""
        return to_json_safe(value)

    @staticmethod
    def _is_jsonpickle_safe(value: Any) -> bool:
        """Check if a value can be safely handled by jsonpickle without producing massive output."""
        import datetime as dt
        from decimal import Decimal
        from uuid import UUID

        return isinstance(
            value,
            (
                str,
                int,
                float,
                bool,
                type(None),
                dt.datetime,
                dt.date,
                dt.time,
                UUID,
                Decimal,
                bytes,
                bytearray,
                set,
                frozenset,
            ),
        )

    def _prepare_for_serialization(
        self,
        value: Any,
        _depth: int = 0,
        _converted: dict[int, Any] | None = None,
    ) -> Any:
        if _depth > 16:
            return f"<{type(value).__qualname__}: max_depth>"
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        converted = {} if _converted is None else _converted
        if isinstance(value, enum.Enum):
            return self._prepare_for_serialization(value.value, _depth + 1, converted)
        if id(value) in converted:
            return converted[id(value)]
        if isinstance(value, dict):
            prepared_dict = {
                k: self._prepare_for_serialization(v, _depth + 1, converted)
                for k, v in value.items()
            }
            converted[id(value)] = prepared_dict
            return prepared_dict
        if isinstance(value, (list, tuple)):
            items = [
                self._prepare_for_serialization(item, _depth + 1, converted)
                for item in value
            ]
            prepared_sequence = _rebuild_sequence(value, items)
            converted[id(value)] = prepared_sequence
            return prepared_sequence
        if self._is_jsonpickle_safe(value):
            return value
        if hasattr(value, "model_dump") or (
            hasattr(value, "dict") and callable(value.dict)
        ):
            return value
        readable = self._serialize_value(value)
        converted[id(value)] = readable
        return readable

    def _send_trace_completion(
        self,
        trace_function_key: str,
        trace_id: str,
        started_at: str,
        ended_at: str,
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        contexts: list[ContextEntry] | None = None,
        experiment_id: str | None = None,
        input_source_trace_id: str | None = None,
        db_snapshot_ref: DbSnapshotRef | None = None,
        db_snapshot_usage: dict[str, Any] | None = None,
        commit_ref: CommitRef | None = None,
        dropped: bool | None = None,
        ingestion_type: str | None = None,
        name: str | None = None,
        replay_attempt: int | None = None,
        replay_scenario_id: str | None = None,
    ) -> None:
        """Send trace completion when a root span ends.

        Args:
            trace_function_key: The trace function key
            trace_id: The trace ID
            started_at: When the trace started
            ended_at: When the trace ended
            session_id: Optional session ID (stored in DB column)
            metadata: Optional metadata (stored in raw trace data)
            contexts: Optional context entries (stored in raw trace data)
            experiment_id: Optional experiment ID, set during a scenario run so the
                server can backfill the trace's experimentId if the trace row was first
                created by this completion request rather than by an earlier span.
            db_snapshot_usage: How the DB branch lease was used during this
                scenario run (neon_branch_id, optional snapshot_timestamp and
                original_trace_id with its deprecated source_trace_id alias,
                and the accessed flag). Only sent when a DB branch lease was
                attached; None omits the object entirely so the server can
                distinguish "no branch" from "branch ignored".
            replay_attempt: 0-based attempt index of this run's trace within its
                experiment, or None outside a scenario run.
            replay_scenario_id: The scenario this trace is a run of, or None when it is
                a run of a trace or was recorded outside a scenario run.
        """
        raw_trace: dict[str, Any] = {
            "id": trace_id,
            "started_at": started_at,
            "ended_at": ended_at,
        }

        if name:
            raw_trace["name"] = name
        if metadata:
            raw_trace["metadata"] = metadata
        if contexts:
            raw_trace["contexts"] = contexts
        if input_source_trace_id is not None:
            raw_trace["input_source_trace_id"] = input_source_trace_id
        if replay_attempt is not None:
            raw_trace["replay_attempt"] = replay_attempt
        if replay_scenario_id is not None:
            raw_trace["replay_scenario_id"] = replay_scenario_id
        if db_snapshot_ref is not None:
            raw_trace["db_snapshot_ref"] = db_snapshot_ref
        if db_snapshot_usage is not None:
            raw_trace["db_snapshot_usage"] = db_snapshot_usage
        if commit_ref is not None:
            raw_trace["commit_ref"] = commit_ref
        if ingestion_type is not None:
            raw_trace["ingestion_type"] = ingestion_type

        payload: dict[str, Any] = {
            "id": trace_id,
            "type": "sdk-function",
            "source": "python-sdk-function",
            "traceFunctionKey": trace_function_key,
            RAW_TRACE_KEY: raw_trace,
            "completed": True,
        }

        if session_id:
            payload["sessionId"] = session_id
        if experiment_id is not None:
            payload["experimentId"] = experiment_id
            payload["testRunId"] = experiment_id
        if dropped:
            payload["dropped"] = True
        sandbox_store_versions = recorded_state_versions(trace_id)
        if sandbox_store_versions:
            payload["sandboxStoreVersions"] = sandbox_store_versions

        self.http_client.send_trace(payload)

    def _sends_span_on_completion(self, context: SpanContext) -> bool:
        if (
            context.get("isRoot", False)
            or context.get("declaredNode", False)
            or context.get("instrumentation") in FRAMEWORK_INSTRUMENTATIONS
        ):
            return True
        return not self._simulation_plan.skips_content(
            context.get("rootTraceFunctionKey"), context.get("spanName", "")
        )

    def _nearest_captured_ancestor_span_id(
        self, stack: list[SpanContext]
    ) -> str | None:
        for context in reversed(stack):
            if self._sends_span_on_completion(context):
                return context["spanId"]
        return None

    def _readable_inputs(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> tuple[Any, bool, int]:
        if exceeds_readable_budget([*args, *kwargs.values()], _MAX_HUMAN_PAYLOAD_BYTES):
            stub, size = _sized_stub(_too_large_stub([]))
            return stub, True, size
        readable, size = _sized_payload(self._serialize_inputs(args, kwargs))
        return readable, False, size

    def _readable_output(self, result: Any) -> tuple[Any, bool, int]:
        if exceeds_readable_budget([result], _MAX_HUMAN_PAYLOAD_BYTES):
            stub, size = _sized_stub(_too_large_stub(result))
            return stub, True, size
        readable, size = _sized_payload(self._serialize_value(result))
        return readable, False, size

    def _input_meta(
        self, args: tuple[Any, ...], kwargs: dict[str, Any], readable: Any
    ) -> InputMeta:
        converted: dict[int, Any] = {}
        prepared_args = [
            self._prepare_for_serialization(arg, _converted=converted) for arg in args
        ]
        prepared_kwargs = {
            k: self._prepare_for_serialization(v, _converted=converted)
            for k, v in kwargs.items()
        }
        return InputMeta.build(prepared_args, prepared_kwargs, readable)

    def _plain_json_input(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> InputContent | None:
        values = [*args, *kwargs.values()]
        shape = plain_json_shape(values, _MAX_HUMAN_PAYLOAD_BYTES)
        if shape is None:
            return None
        if shape.too_large:
            stub, size = _sized_stub(_too_large_stub([]))
            return InputContent(stub, size, None, True)
        return plain_json_input(
            values, list(kwargs), shape.nodes, _MAX_HUMAN_PAYLOAD_BYTES
        )

    def _input_content(
        self,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        shared: SharedSpanContent | None,
    ) -> InputContent:
        if shared is not None:
            prepared = shared.input_for(args, kwargs, _MAX_HUMAN_PAYLOAD_BYTES)
            if prepared is not None:
                return prepared
        content = self._plain_json_input(args, kwargs)
        if content is None:
            readable, too_large, size = self._readable_inputs(args, kwargs)
            meta = None if too_large else self._input_meta(args, kwargs, readable)
            content = InputContent(readable, size, meta, too_large)
        if shared is not None:
            shared.keep_input(args, kwargs, content)
        return content

    def _plain_json_output(self, result: Any) -> OutputContent | None:
        shape = plain_json_shape([result], _MAX_HUMAN_PAYLOAD_BYTES)
        if shape is None:
            return None
        if shape.too_large:
            stub, size = _sized_stub(_too_large_stub(result))
            return OutputContent(stub, size, None)
        return plain_json_output(result, shape.nodes, _MAX_HUMAN_PAYLOAD_BYTES)

    def _output_content(
        self, result: Any, shared: SharedSpanContent | None
    ) -> OutputContent:
        prepared = shared.output_for(result) if shared is not None else None
        if prepared is not None:
            return prepared
        content = self._plain_json_output(result)
        if content is None:
            readable, too_large, size = self._readable_output(result)
            meta = (
                None
                if too_large
                else build_output_meta(
                    self._prepare_for_serialization(result), readable
                )
            )
            content = OutputContent(readable, size, meta)
        if shared is not None:
            shared.keep_output(result, content)
        return content

    def _span_content(
        self,
        raw_args: tuple[Any, ...],
        raw_kwargs: dict[str, Any],
        result: Any,
        on_payload_bytes: Callable[[int], None] | None = None,
        shared_content: SharedSpanContent | None = None,
    ) -> dict[str, Any]:
        input_content = self._input_content(raw_args, raw_kwargs, shared_content)
        output_content = self._output_content(result, shared_content)
        if on_payload_bytes is not None:
            on_payload_bytes(input_content.size + output_content.size)
        return {**input_content.fields(), **output_content.fields()}

    def _send_span(
        self,
        trace_function_key: str,
        trace_id: str,
        span_id: str,
        parent_span_id: str | None,
        raw_args: tuple[Any, ...],
        raw_kwargs: dict[str, Any],
        result: Any,
        error: str | None,
        started_at: str,
        ended_at: str,
        root_trace_function_key: str | None = None,
        function_name: str | None = None,
        span_name: str | None = None,
        span_type: SpanType = "custom",
        contexts: list[ContextEntry] | None = None,
        prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
        experiment_id: str | None = None,
        input_source_span_id: str | None = None,
        is_root_span: bool = False,
        mocked: bool = False,
        mock_target: MockTarget | None = None,
        mock_source: MockSource | None = None,
        sandbox_access: dict[str, Any] | None = None,
        runtime: dict[str, Any] | None = None,
        function_id: str | None = None,
        function_file: str | None = None,
        function_line: int | None = None,
        nested_trace: TraceLink | None = None,
        enclosing_trace: TraceLink | None = None,
        instrumentation: SpanInstrumentation = "span",
        variant: str | None = None,
        declared_node: bool = False,
        nearest_captured_ancestor_span_id: str | None = None,
        replay_reusable: bool = False,
        replay_json_safe: bool = False,
        on_payload_bytes: Callable[[int], None] | None = None,
        shared_content: SharedSpanContent | None = None,
    ) -> None:
        """Send span data to the server.

        Args:
            experiment_id: Optional experiment ID to include in the payload.
            is_root_span: Whether this is a root span (no parent).
            mocked: True when this span was served from the original trace's
                recorded output during a scenario run instead of re-executing, so the
                trace view can mark it.
            mock_target: What the mock replaced ("output" for every mock today,
                since both paths short-circuit the call).
            mock_source: Where the substituted value came from: "recorded" for
                the original trace's own, "override" for a caller-supplied one,
                "sandbox" for a sandbox's answer.
            sandbox_access: The read or write a sandbox answered this span
                with, sent as its own field so the server keeps it on the span.
            runtime: Where the span executed: thread_id and thread_name always,
                parent_thread_id when the parent span's thread is known, and
                submit_thread_id/submit_thread_name when the
                trace_across_threads wrapper dispatched this execution.
        """
        resolved_span_name = span_name or trace_function_key
        span_data: dict[str, Any] = {
            "name": resolved_span_name,
            "type": span_type,
        }
        if replay_reusable or replay_json_safe:
            span_data["replay_reusable"] = replay_reusable
            span_data["replay_json_safe"] = (
                replay_json_safe
                and error is None
                and json_fingerprint([list(raw_args), raw_kwargs, result]) is not None
            )
        if (
            instrumentation not in FRAMEWORK_INSTRUMENTATIONS
            and not declared_node
            and (
                self._simulation_plan.skips_content(
                    _resolve_root_trace_function_key(
                        root_trace_function_key, trace_id, trace_function_key
                    ),
                    resolved_span_name,
                )
                or (parent_span_id is not None and self._simulation_plan.unreadable())
            )
        ):
            span_data[CONTENT_OFF_KEY] = True
            prompt = None
        elif service_calls.content_withheld.get() is not None:
            span_data[CONTENT_WITHHELD_KEY] = service_calls.content_withheld.get()
        else:
            span_data.update(
                self._span_content(
                    raw_args,
                    raw_kwargs,
                    result,
                    on_payload_bytes=on_payload_bytes,
                    shared_content=shared_content,
                )
            )

        if function_name is not None:
            span_data["function_name"] = function_name

        if function_id is not None:
            span_data["function_id"] = function_id
        if function_file is not None:
            span_data["function_file"] = function_file
        if function_line is not None:
            span_data["function_line"] = function_line

        if nested_trace is not None:
            span_data["nested_trace_id"] = nested_trace["trace_id"]
            span_data["nested_trace_function_key"] = nested_trace["trace_function_key"]
            if "span_id" in nested_trace:
                span_data["nested_root_span_id"] = nested_trace["span_id"]
        if enclosing_trace is not None:
            span_data["enclosing_trace_id"] = enclosing_trace["trace_id"]
            span_data["enclosing_trace_function_key"] = enclosing_trace[
                "trace_function_key"
            ]
            if "span_id" in enclosing_trace:
                span_data["enclosing_span_id"] = enclosing_trace["span_id"]

        if error is not None:
            span_data["error"] = error
            span_data["error_source"] = "code"

        if contexts is not None:
            span_data["contexts"] = contexts

        if prompt is not None:
            span_data["prompt"] = prompt

        if metadata is not None:
            span_data["metadata"] = metadata

        if runtime is not None:
            span_data["runtime"] = runtime

        if variant is not None:
            span_data["variant"] = variant

        raw_span: dict[str, Any] = {
            "id": span_id,
            "trace_id": trace_id,
            "started_at": started_at,
            "ended_at": ended_at,
            "span_data": span_data,
            "span_origin": make_span_origin(instrumentation),
        }
        if parent_span_id is not None:
            raw_span["parent_id"] = parent_span_id
        if (
            nearest_captured_ancestor_span_id is not None
            and nearest_captured_ancestor_span_id != parent_span_id
        ):
            raw_span["nearest_captured_ancestor_id"] = nearest_captured_ancestor_span_id
        if input_source_span_id is not None:
            raw_span["input_source_span_id"] = input_source_span_id

        payload: dict[str, Any] = {
            "id": span_id,
            "traceId": trace_id,
            "type": "sdk-function",
            "source": "python-sdk-function",
            "sourceTraceId": trace_id,
            "traceFunctionKey": trace_function_key,
            "rawSpan": raw_span,
        }

        if root_trace_function_key is not None:
            payload[ROOT_TRACE_FUNCTION_KEY_FIELD] = root_trace_function_key

        if declared_node:
            payload[DECLARED_IN_CODE_FIELD] = True

        payload[SPAN_SHAPE_FIELD] = span_shape_of(raw_args, raw_kwargs, result)

        if experiment_id is not None:
            payload["experimentId"] = experiment_id
            payload["testRunId"] = experiment_id

        if mocked:
            payload["mocked"] = True

        if mock_target is not None:
            payload["mockTarget"] = mock_target

        if mock_source is not None:
            payload["mockSource"] = mock_source

        if sandbox_access is not None:
            payload["sandboxAccess"] = sandbox_access

        # If drop() was called on this trace, suppress the span PAYLOAD upload
        # for every span that completes after the flag was set. The trace
        # completion below still rides out with dropped: true, so the server
        # scrubs any sibling spans that already raced out before the flag was
        # set. Skipping the upload here avoids shipping payloads the server
        # will only discard.
        drop_state = _active_trace_states.get(trace_id)
        trace_dropped = bool(drop_state and drop_state.get("dropped"))

        if not trace_dropped:
            self.http_client.send_span(payload)

        if is_root_span:
            replay_ctx = _replay_context.get()
            trace_state = _active_trace_states.get(trace_id)
            # Built AFTER the wrapped fn finished (the root span ends once the
            # fn returns), so `accessed` reflects whether customer code
            # obtained the branch URL during this item. None (omitted) when no
            # lease was attached, so the server can distinguish "no branch"
            # from "branch ignored".
            db_snapshot_usage: dict[str, Any] | None = None
            if replay_ctx is not None:
                lease = replay_ctx.get("db_branch_lease")
                if lease:
                    db_snapshot_usage = {
                        "neon_branch_id": lease.get("neonBranchId"),
                    }
                    snapshot_timestamp = lease.get("snapshotTimestamp")
                    if snapshot_timestamp:
                        db_snapshot_usage["snapshot_timestamp"] = snapshot_timestamp
                    region = lease.get("region")
                    if region:
                        db_snapshot_usage["region"] = region
                    original_trace_id = replay_ctx.get("source_bitfab_trace_id")
                    if original_trace_id:
                        db_snapshot_usage["original_trace_id"] = original_trace_id
                        # Deprecated wire alias, kept so this SDK still reports
                        # usage against servers that predate the rename.
                        db_snapshot_usage["source_trace_id"] = original_trace_id
                    db_snapshot_usage["accessed"] = (
                        replay_ctx.get("db_snapshot_accessed") is True
                    )
                    timings = replay_ctx.get("db_branch_timings")
                    if timings:
                        db_snapshot_usage["timings"] = timings
            self._send_trace_completion(
                trace_function_key=trace_function_key,
                trace_id=trace_id,
                started_at=trace_state.get("startedAt", started_at)
                if trace_state
                else started_at,
                ended_at=ended_at,
                session_id=trace_state.get("sessionId") if trace_state else None,
                name=trace_state.get("name") if trace_state else None,
                metadata=caller_trace_metadata(trace_id),
                contexts=trace_state.get("contexts") if trace_state else None,
                experiment_id=trace_state.get("experimentId") if trace_state else None,
                input_source_trace_id=trace_state.get("inputSourceTraceId")
                if trace_state
                else None,
                db_snapshot_ref=trace_state.get("dbSnapshotRef")
                if trace_state
                else None,
                db_snapshot_usage=db_snapshot_usage,
                commit_ref=current_commit_ref(),
                dropped=trace_state.get("dropped") if trace_state else None,
                ingestion_type=trace_state.get("ingestionType")
                if trace_state
                else None,
                replay_attempt=trace_state.get("replayAttempt")
                if trace_state
                else None,
                replay_scenario_id=trace_state.get("replayScenarioId")
                if trace_state
                else None,
            )
            _active_trace_states.pop(trace_id, None)
            trace_finished(trace_id)
            retire_trace_metadata(trace_id)


class BitfabFunction:
    """Represents a Bitfab function that can wrap user functions for tracing.

    This provides a fluent API for binding a trace_function_key once and
    then wrapping multiple functions with that key.

    Example usage:
        ```python
        client = Bitfab(api_key="your-api-key")

        order_func = client.get_function("order-processing")


        @order_func.span()
        def process_order(order_id: str):
            pass


        @order_func.span()
        def validate_order(order_id: str):
            pass
        ```
    """

    def __init__(self, client: Bitfab, trace_function_key: str):
        """Initialize a BitfabFunction.

        Args:
            client: The Bitfab client instance
            trace_function_key: The trace function key for grouping spans
        """
        self._client = client
        self._trace_function_key = trace_function_key

    def span(
        self,
        *,
        name: str | None = None,
        type: SpanType = "custom",
        capture_when: CaptureWhen = "always",
        test_run_id: str | None = None,
        mock_on_replay: bool = False,
        replay_reusable: bool = False,
        finalize: Callable[[Any], Any] | None = None,
        experiment_id: str | None = None,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        """Decorator to wrap a function and automatically create a span.

        Deprecated: use :meth:`trace` on this function's key instead, with
        ``client.node`` for a call that needs its own name, type, or mocking
        policy. ``span`` keeps working and nothing warns at runtime. On Python
        before 3.12, ``trace`` records only its root, so ``span`` is still the
        way to record nested calls there.

        Example usage:
            ```python
            order_func = client.get_function("order-processing")


            @order_func.span()
            def process_order(order_id: str):
                # ... process order
                pass


            # With explicit span name and type
            @order_func.span(name="SafetyValidator", type="guardrail")
            def check_safety(content: str):
                pass
            ```

        Args:
            name: The name of the span. Defaults to the function name if available, otherwise the trace_function_key.
            type: The type of span. Defaults to "custom". Options: llm, agent, function, guardrail, handoff, custom
            capture_when: Controls whether the span may start a new trace. See
                ``Bitfab.span`` for details.
            test_run_id: Deprecated alias for ``experiment_id``.
            mock_on_replay: When True, a scenario run reuses this span's recorded output
                under the default ``mock="marked"`` strategy. See ``Bitfab.span`` for
                details.
            replay_reusable: Experimental output-only subtree reuse. See
                ``Bitfab.span`` for the lossless JSON and no-hidden-effects contract.
            finalize: Optional callable to record a serializable view of a streaming
                result as the span output. See ``Bitfab.span`` for details.
            experiment_id: Attributes the span to an experiment. See ``Bitfab.span``
                for details.

        Returns:
            A decorator that wraps functions to create spans
        """
        return self._client.span(
            self._trace_function_key,
            name=name,
            type=type,
            capture_when=capture_when,
            mock_on_replay=mock_on_replay,
            replay_reusable=replay_reusable,
            finalize=finalize,
            experiment_id=resolve_experiment_id(
                experiment_id, test_run_id, where="BitfabFunction.span"
            ),
        )

    def trace(
        self,
        *,
        name: str | None = None,
        type: SpanType = "custom",
        mock_on_replay_default: bool = False,
        max_captured_subtree_spans: int | None = None,
        max_payload_bytes_per_function: int | None = None,
        exclude: Collection[str] = (),
        include_wrappers: bool = False,
        include_packages: Collection[str] = (),
        max_depth: int | None = None,
    ) -> Callable[[Callable[P, T]], Callable[P, T]]:
        """Create a trace decorator bound to this function's key.

        This is equivalent to ``client.trace(key, ...)`` and supports the same
        subtree capture, node configuration, and mocking behavior.

        Args:
            name: Root span name. Defaults to the decorated function name.
            type: Root span type. Descendants are typed ``"function"``.
            mock_on_replay_default: Mocking default for configured nodes.
            max_captured_subtree_spans: Cap on discovered calls sent with
                their inputs and outputs (default 500), so a hot loop cannot
                produce an unbounded trace. It does not count declared nodes,
                nested trace roots, framework integration spans, or spans the
                loaded sim plan turned capture off for, so those keep recording
                past it. Spans sent without inputs and outputs only because the
                sim plan could not be read still count toward it. Past it,
                further discovered calls with capture on record nothing.
                LLM calls (BAML, Jev, and the provider client calls ``trace()``
                records) never count and keep recording past it, so the
                trace's token usage and cost stay complete. Resolved from this
                argument, then
                ``Bitfab(max_captured_subtree_spans=...)``, then
                ``BITFAB_MAX_CAPTURED_SUBTREE_SPANS``, then 500.
            max_payload_bytes_per_function: Maximum serialized bytes of
                inputs and outputs that one discovered function may record
                within a single call of the root (default 250,000,000). Once a
                function has recorded this much, its later calls beneath that
                root call are not recorded. Declared nodes and LLM calls do not
                count toward it.
            exclude: Function names never recorded as descendants.
            include_wrappers: Record decorator wrappers when True.
            include_packages: Installed packages whose calls are recorded
                like first-party calls, added to
                ``Bitfab(include_packages=...)``. See ``client.trace``.
            max_depth: Deprecated and ignored, with a ``DeprecationWarning``.
                Use ``max_captured_subtree_spans``. See ``client.trace``.

        Returns:
            A decorator wrapping a function as an automatically expanded trace
            root under this handle's trace function key.
        """
        if max_depth is not None:
            _warn_max_depth_removed()
        return self._client.trace(
            self._trace_function_key,
            name=name,
            type=type,
            mock_on_replay_default=mock_on_replay_default,
            max_captured_subtree_spans=max_captured_subtree_spans,
            max_payload_bytes_per_function=max_payload_bytes_per_function,
            exclude=exclude,
            include_wrappers=include_wrappers,
            include_packages=include_packages,
        )

    def get_claude_agent_handler(self):
        """Get a Claude Agent SDK handler bound to this function's key.

        Equivalent to ``Bitfab.get_claude_agent_handler(key)`` but reuses the
        key bound on this handle, so an outer ``span`` root and the handler
        share one key without repeating the string. With a matching key, the
        outer span is the runnable root and every handler span nests beneath
        it.

        Use the handler inside this handle's ``span`` body so its spans capture
        the enclosing root; framework calls made with no active span record
        their own root instead.

        Example::

            pipeline = client.get_function("my-agent")


            @pipeline.span(type="agent")
            async def run_agent(prompt: str):
                handler = pipeline.get_claude_agent_handler()
                options = handler.instrument_options(ClaudeAgentOptions(...))
                ...

        Returns:
            A BitfabClaudeAgentHandler configured for this client and key
        """
        return self._client.get_claude_agent_handler(self._trace_function_key)

    def get_langgraph_callback_handler(self):
        """Get a LangGraph/LangChain callback handler bound to this key.

        Equivalent to ``Bitfab.get_langgraph_callback_handler(key)`` but reuses
        the key bound on this handle, so an outer ``span`` root and the handler
        share one key without repeating the string. With a matching key, the
        outer span is the runnable root and the LangGraph spans nest beneath
        it.

        Use the handler inside this handle's ``span`` body so its spans capture
        the enclosing root; framework calls made with no active span record
        their own root instead.

        Example::

            pipeline = client.get_function("my-pipeline")


            @pipeline.span(type="agent")
            def run_agent(query: str):
                handler = pipeline.get_langgraph_callback_handler()
                return agent.invoke(
                    {"messages": [...]}, config={"callbacks": [handler]}
                )

        Returns:
            A BitfabLangGraphCallbackHandler configured for this client and key
        """
        return self._client.get_langgraph_callback_handler(self._trace_function_key)

    def get_langchain_callback_handler(self):
        """Get a LangChain callback handler bound to this key.

        Alias of :meth:`get_langgraph_callback_handler`. LangChain chains and
        LangGraph graphs share the same callback system, so one bound handler
        serves both.

        Returns:
            A BitfabLangGraphCallbackHandler configured for this client and key
        """
        return self._client.get_langchain_callback_handler(self._trace_function_key)

    def get_langgraph_integration(
        self,
        *,
        mock_tools_on_replay: MockToolsOnReplay = False,
    ) -> BitfabLangGraphIntegration:
        """Get the experimental LangGraph integration bound to this key.

        This API may change before it is stable.

        Args:
            mock_tools_on_replay: Which tool calls a scenario run answers with the
                recorded result instead of running the tool: ``False`` (the
                default) none, so every tool runs live, ``True`` every tool, a
                list or tuple of tool names only those,
                ``"recorded-or-placeholder"`` every tool, with a placeholder
                result for a tool call the recorded run never made instead of
                failing the scenario item, and ``"recorded-or-live"`` every tool
                call the recording made with the same arguments, running the
                live tool, real effects included, for any other.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
        """
        return self._client.get_langgraph_integration(
            self._trace_function_key,
            mock_tools_on_replay=mock_tools_on_replay,
        )

    def get_livekit_integration(
        self,
        *,
        mock_tools_on_replay: MockToolsOnReplay = False,
        call_trace_function_key: str | None = None,
        trace_each_turn: bool = False,
        redact: Callable[..., str] | None = None,
    ) -> BitfabLiveKitIntegration:
        """Get the experimental LiveKit Agents integration bound to this key.

        Equivalent to ``Bitfab.get_livekit_integration(key)``; see that method
        for what it records and runs. This API may change before it is
        stable.

        Args:
            mock_tools_on_replay: Which tool calls a scenario run answers with the
                recorded result instead of running the tool: ``False`` (the
                default) none, so every tool runs live, ``True`` every tool, a
                list or tuple of tool names only those,
                ``"recorded-or-placeholder"`` every tool, with a placeholder
                result for a tool call the recorded run never made instead of
                failing the scenario item, and ``"recorded-or-live"`` every tool
                call the recording made with the same arguments, running the
                live tool, real effects included, for any other.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
                A LiveKit tool whose recorded result hands off to another agent
                always runs.
            call_trace_function_key: Also records each whole call as one trace
                under this key.
            trace_each_turn: Also saves each turn as its own trace, so
                ``run_turn`` can run it alone, when it runs inside another
                trace, such as its whole call's. Defaults to ``False``.
            redact: Called with each piece of text before it is recorded,
                returning the text to record.
        """
        return self._client.get_livekit_integration(
            self._trace_function_key,
            mock_tools_on_replay=mock_tools_on_replay,
            call_trace_function_key=call_trace_function_key,
            trace_each_turn=trace_each_turn,
            redact=redact,
        )

    def get_retell_integration(
        self,
        *,
        retell_client: Any = None,
        mock_tools_on_replay: MockToolsOnReplay = False,
        trace_each_turn: bool = False,
    ):
        """Get the experimental Retell.ai integration bound to this key.

        Equivalent to ``Bitfab.get_retell_integration(key)``; see that method
        for what it records and runs. This API may change before it is
        stable.

        Args:
            mock_tools_on_replay: Which tool calls a scenario run answers with the
                recorded result instead of running the tool: ``False`` (the
                default) none, so every tool runs live, ``True`` every tool, a
                list or tuple of tool names only those,
                ``"recorded-or-placeholder"`` every tool, with a placeholder
                result for a tool call the recorded run never made instead of
                failing the scenario item, and ``"recorded-or-live"`` every tool
                call the recording made with the same arguments, running the
                live tool, real effects included, for any other.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
                Retell answers mocked tools itself and can hold one next
                recorded result per tool at a time: one per reply, or one per
                call with ``simulated_caller=True``.
            trace_each_turn: ``True`` also records each turn of a call as a trace of
                its own, which ``run_turn`` needs. ``False`` (the default)
                records one trace for the call, with its turns as spans in it.
        """
        return self._client.get_retell_integration(
            self._trace_function_key,
            retell_client=retell_client,
            mock_tools_on_replay=mock_tools_on_replay,
            trace_each_turn=trace_each_turn,
        )

    def get_browserbase_integration(
        self,
        *,
        browserbase_client: Any = None,
        mock_steps_on_replay: bool = False,
        trace_each_step: bool = False,
        redact: Callable[..., str] | None = None,
        metadata: Any = None,
        should_record: Callable[[Any], bool] | None = None,
        capture_bodies_from: Collection[str] | None = None,
        skip_bodies_from: Collection[str] = (),
        capture_timeout: float | None = None,
        request_body_key: str | bytes | None = None,
    ) -> BitfabBrowserbaseIntegration:
        """Get the experimental Browserbase integration bound to this key.

        Equivalent to ``Bitfab.get_browserbase_integration(key)``; see that
        method for what it records and runs. This API may change before it
        is stable.
        """
        return self._client.get_browserbase_integration(
            self._trace_function_key,
            browserbase_client=browserbase_client,
            mock_steps_on_replay=mock_steps_on_replay,
            trace_each_step=trace_each_step,
            redact=redact,
            metadata=metadata,
            should_record=should_record,
            capture_bodies_from=capture_bodies_from,
            skip_bodies_from=skip_bodies_from,
            capture_timeout=capture_timeout,
            request_body_key=request_body_key,
        )

    def get_deep_agents_integration(
        self,
        *,
        mock_tools_on_replay: MockToolsOnReplay = False,
    ) -> BitfabLangGraphIntegration:
        """Get the experimental LangChain Deep Agents integration bound to this key.

        Equivalent to ``Bitfab.get_deep_agents_integration(key)``; see that
        method for what it records and runs. This API may change before it
        is stable.

        Example::

            research = client.get_function("research-agent")
            integration = research.get_deep_agents_integration()
            agent = integration.create_deep_agent(
                model=model,
                tools=[internet_search],
            )
            result = agent.invoke({"messages": [{"role": "user", "content": "..."}]})

        Args:
            mock_tools_on_replay: Which tool calls a scenario run answers with the
                recorded result instead of running the tool: ``False`` (the
                default) none, so every tool runs live, ``True`` every tool, a
                list or tuple of tool names only those,
                ``"recorded-or-placeholder"`` every tool, with a placeholder
                result for a tool call the recorded run never made instead of
                failing the scenario item, and ``"recorded-or-live"`` every tool
                call the recording made with the same arguments, running the
                live tool, real effects included, for any other.
                A mapping of tool names mocks only those tools and picks, for
                each, what a call gets when no recorded call has the same
                arguments: ``"recorded-or-fail"`` fails the item,
                ``"next-recorded"`` answers with that tool's next unused
                recorded result in call order and fails the item once none is
                left, ``"recorded-or-placeholder"`` answers with the
                placeholder result, and ``{"placeholder": result}`` answers
                with your own JSON result. A named tool does not run live
                because its arguments are new. A scenario run with ``mock="none"``
                still runs every tool live.
        """
        return self._client.get_deep_agents_integration(
            self._trace_function_key,
            mock_tools_on_replay=mock_tools_on_replay,
        )

    def wrap_baml(
        self,
        method_or_client: Any,
        method: Callable[..., Any] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a BAML client method to auto-extract prompt and LLM metadata.

        Delegates to ``Bitfab.wrap_baml``. See that method for details.

        Unlike the other methods on this handle, ``wrap_baml`` does NOT use the
        bound key: it opens no span of its own. It enriches the *current* span
        (via ``get_current_span().set_prompt()`` / ``add_context()``), so call
        it inside a function wrapped by this handle's ``span`` decorator -- the
        bound key keys that wrapper, and the BAML prompt/metadata attach to it.

        Args:
            method_or_client: Either a BAML method (uses constructor baml_client) or the BAML client instance
            method: The BAML method when the first argument is a client

        Returns:
            An async wrapper with the same signature that auto-instruments the call
        """
        return self._client.wrap_baml(method_or_client, method)

    def wrap_jev(
        self,
        fn: Callable[..., Any],
        *,
        on_reply: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that calls Jev (TypeSafe's System One model) to
        record the reply's model, token usage, and duration.

        Delegates to ``Bitfab.wrap_jev``. See that method for details.

        Like ``wrap_baml``, it does not use the bound key and opens no span of
        its own: it writes onto the span that is current when the call starts.

        Args:
            fn: A function, sync or async, that calls Jev and returns its reply
            on_reply: Called with each reply after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_jev(fn, on_reply=on_reply)

    def wrap_openrouter(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a chat completion to OpenRouter to
        record the call's prompt, model, token usage, cost, and duration.

        Delegates to ``Bitfab.wrap_openrouter``. See that method for details.

        Like ``wrap_jev``, it does not use the bound key and opens no span of
        its own: it writes onto the span that is current when the call starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the chat completion
            on_response: Called with each chat completion after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_openrouter(fn, on_response=on_response)

    def wrap_anthropic(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a message to the Anthropic API to record
        the call's prompt, model, token usage, and duration.

        Delegates to ``Bitfab.wrap_anthropic``. See that method for details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the message
            on_response: Called with each message after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_anthropic(fn, on_response=on_response)

    def wrap_openai_responses(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a request to the OpenAI Responses API to
        record the call's prompt, model, token usage, and duration.

        Delegates to ``Bitfab.wrap_openai_responses``. See that method for
        details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the response
            on_response: Called with each response after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_openai_responses(fn, on_response=on_response)

    def wrap_openai_chat(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a chat completion to the OpenAI API to record
        the call's prompt, model, token usage, and duration.

        Delegates to ``Bitfab.wrap_openai_chat``. See that method for details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the chat completion
            on_response: Called with each chat completion after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_openai_chat(fn, on_response=on_response)

    def wrap_openai_embeddings(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends an embeddings request to the OpenAI API to
        record the call's model, token usage, and duration.

        Delegates to ``Bitfab.wrap_openai_embeddings``. See that method for details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the embeddings response
            on_response: Called with each embeddings response after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_openai_embeddings(fn, on_response=on_response)

    def wrap_openai_transcriptions(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends audio to the OpenAI transcriptions API to
        record the call's model, usage, and duration.

        Delegates to ``Bitfab.wrap_openai_transcriptions``. See that method for details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the transcription
            on_response: Called with each transcription after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_openai_transcriptions(fn, on_response=on_response)

    def wrap_gemini(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends a ``generate_content`` request to Gemini to
        record the call's prompt, model, token usage, and duration.

        Delegates to ``Bitfab.wrap_gemini``. See that method for details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the response
            on_response: Called with each response after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_gemini(fn, on_response=on_response)

    def wrap_gemini_embeddings(
        self,
        fn: Callable[..., Any],
        *,
        on_response: Callable[[Any], None] | None = None,
    ) -> Callable[..., Any]:
        """Wrap a function that sends an ``embed_content`` request through the
        ``google-genai`` client to record the call's input, model, token
        usage, and duration.

        Delegates to ``Bitfab.wrap_gemini_embeddings``. See that method for
        details.

        Like ``wrap_openrouter``, it does not use the bound key and opens no
        span of its own: it writes onto the span that is current when the call
        starts.

        Args:
            fn: A function, sync or async, that sends the request and returns
                the embedding response
            on_response: Called with each response after it is recorded

        Returns:
            A wrapper with the same signature and name as ``fn``
        """
        return self._client.wrap_gemini_embeddings(fn, on_response=on_response)
