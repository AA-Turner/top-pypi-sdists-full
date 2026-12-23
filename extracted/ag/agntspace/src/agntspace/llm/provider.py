"""Universal LLM provider via LiteLLM.

Supports 100+ providers through a single interface.
Model format: "provider/model" (e.g., "anthropic/claude-opus-4-8",
"openai/gpt-5.4", "ollama/llama3", "gemini/gemini-2.5-flash").

No provider-specific code. New providers work automatically
when LiteLLM updates.

Includes retry with exponential backoff for transient errors and
optional failover to a fallback model.
"""

from __future__ import annotations

import asyncio
import contextvars
import logging
import re
import time
from collections.abc import AsyncIterator
from contextlib import contextmanager

import litellm

from agntspace.llm import ollama_readiness
from agntspace.llm.base import (
    LLMError,
    LLMProvider,
    LLMResponse,
    Message,
    StreamChunk,
    ToolCall,
    VisionUnavailableError,
    unparseable_arguments,
)
from agntspace.llm.ollama_context import (
    DEFAULT_POLICY,
    ContextPolicy,
    choose_num_ctx,
    estimate_text_tokens,
    probe_fit_ceiling,
)
from agntspace.llm.ollama_discovery import OLLAMA_BASE, release_other_ollama_models
from agntspace.llm.ollama_readiness import DEFAULT_READINESS, ReadinessPolicy
from agntspace.llm.progress import notify_llm_progress

log = logging.getLogger(__name__)

# Suppress LiteLLM's verbose logging
litellm.suppress_debug_info = True
litellm.set_verbose = False


# ── provider-unreachable cache ───────────────────────────────────────────
#
# When a provider (ollama daemon at localhost:11434, anthropic API host, etc.)
# is confirmed unreachable, every subsequent background LLM caller — pre-warm,
# mention indexer, daily cycle, prediction engine, news watcher — discovers
# the same failure independently and burns 3 retry attempts × ~7s backoff,
# logging WARNING each retry. Result on boot: ~18 redundant warnings for ONE
# underlying network failure.
#
# This cache short-circuits that storm: first connection-class failure marks
# the provider unreachable for RECHECK_UNREACHABLE_AFTER seconds; subsequent
# callers fail fast at INFO with a single line. First success after the
# window clears the cache and normal retry behavior resumes.
#
# Scope is PER-PROVIDER (the provider prefix: "ollama", "anthropic",
# "openai") not per-model. Multiple models served by the same daemon share
# one unreachability state. Module-level so all UniversalProvider instances
# see the same cache (single process, one Ollama daemon).
#
# arch:deterministic — provider-unreachability is an infrastructure signal,
# not strategy. Threshold is hardcoded by design; tuning is via the timeout
# constants below, not skill YAML.
_PROVIDER_UNREACHABLE_CACHE: dict[str, float] = {}
RECHECK_UNREACHABLE_AFTER: float = 60.0  # seconds; expires entry, allows one retry to test recovery

# A caller that will retry the same job on another model sets this for the
# attempt it expects may fail. The exception still propagates. The activity
# row does not: that row is what the UI titles "LLM error", and a recovered
# receipt read should not toast a failure.
_SUPPRESS_LLM_FAILURE_EVENT: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "agntspace_suppress_llm_failure_event",
    default=False,
)


@contextmanager
def suppress_llm_failure_event():
    """Skip the user-facing LLM-error activity row for the enclosed call."""
    token = _SUPPRESS_LLM_FAILURE_EVENT.set(True)
    try:
        yield
    finally:
        _SUPPRESS_LLM_FAILURE_EVENT.reset(token)


def _provider_key(model: str) -> str:
    """Extract the provider prefix from a model string.

    ``ollama/gemma3:27b`` → ``ollama``
    ``anthropic/claude-sonnet-4-6`` → ``anthropic``
    ``openai/gpt-5.4`` → ``openai``
    Bare ``gpt-4`` → ``unknown`` (no provider prefix).
    """
    if not model or "/" not in model:
        return "unknown"
    return model.split("/", 1)[0]


def _is_provider_unreachable(model: str, *, now: float | None = None) -> bool:
    """True iff this model's provider was marked unreachable within the
    last RECHECK_UNREACHABLE_AFTER seconds.

    Self-expiring: lazy-prunes the entry when it's past the window so the
    next caller of the same provider gets ONE retry attempt to test recovery.
    """
    key = _provider_key(model)
    until = _PROVIDER_UNREACHABLE_CACHE.get(key)
    if until is None:
        return False
    current = now if now is not None else time.monotonic()
    if current >= until:
        # Expired — lazy-prune so the next caller actually tries.
        _PROVIDER_UNREACHABLE_CACHE.pop(key, None)
        return False
    return True


def _mark_provider_unreachable(model: str, *, reason: str = "") -> None:
    """Mark this model's provider unreachable for RECHECK_UNREACHABLE_AFTER
    seconds. Idempotent — re-marking extends the window.
    """
    key = _provider_key(model)
    if key == "unknown":
        return  # Don't cache for bare model strings — can't disambiguate providers
    _PROVIDER_UNREACHABLE_CACHE[key] = time.monotonic() + RECHECK_UNREACHABLE_AFTER
    log.info(
        "LLM provider %s marked unreachable for %.0fs%s",
        key, RECHECK_UNREACHABLE_AFTER,
        f" ({reason})" if reason else "",
    )


def _clear_provider_unreachable(model: str) -> None:
    """Clear the unreachability flag for this model's provider. Called on
    successful LLM calls so a recovered provider auto-resumes normal retry
    behavior on the next call.
    """
    key = _provider_key(model)
    if _PROVIDER_UNREACHABLE_CACHE.pop(key, None) is not None:
        log.info("LLM provider %s reachable again — clearing unreachable flag", key)


def _is_connection_error(err: LLMError) -> bool:
    """True iff this LLMError is a connection-class failure (network /
    DNS / refused / unreachable) — the class we cache. Timeouts deliberately
    excluded: a timeout might just mean the model is slow, not that the
    provider is down. Cache only on the unambiguous "cannot reach" signal.
    """
    try:
        return "cannot reach" in (err.reason or "").lower()
    except Exception:  # noqa: BLE001
        return False

# ── error classification ─────────────────────────────────────────────────

# (pattern, reason, retryable, provider_wide)
# provider_wide: every later call fails the same way, so the work queue
# pauses and retries when a probe succeeds. A per-request rejection
# (context window, content policy) dead-letters that job only.
_ERROR_PATTERNS: list[tuple[re.Pattern, str, bool, bool]] = [
    (re.compile(r"credit balance is too low", re.I), "API credit balance is too low — top up at your provider's billing page.", False, True),
    (re.compile(r"invalid.*api.?key|incorrect.*api.?key|authentication", re.I), "Invalid API key — check your credentials in Settings.", False, True),
    (re.compile(r"rate.?limit|too many requests|429", re.I), "Rate limited by the provider — try again in a moment.", True, False),
    (re.compile(r"quota|exceeded.*limit", re.I), "API quota exceeded — check your plan limits.", False, True),
    (re.compile(r"model.*not found|does not exist|invalid model", re.I), "Model not found — check the model name in Settings.", False, True),
    (re.compile(r"unsupported parameter.*max_tokens|use 'max_completion_tokens'", re.I), "This model rejects max_tokens (it wants max_completion_tokens) — a gap in AgntSpace's provider adapter for this model, not a long message.", False, True),
    (re.compile(r"context.?length|too.?long|maximum context|exceeds.*context", re.I), "Message too long for the model's context window.", False, False),
    (re.compile(r"timeout|timed out", re.I), "Request timed out — the provider may be slow or unreachable.", True, False),
    (re.compile(r"connection|connect|unreachable|refused", re.I), "Cannot reach the LLM provider — check your network or provider URL.", True, False),
    (re.compile(r"overloaded|capacity|503", re.I), "Provider is overloaded — try again shortly.", True, False),
    (re.compile(r"content.*policy|safety|blocked|moderation", re.I), "Message blocked by provider's content policy.", False, False),
    (re.compile(r"500|internal.?server.?error", re.I), "Provider internal error.", True, False),
    (re.compile(r"502|bad.?gateway", re.I), "Provider gateway error.", True, False),
]


# GPT-5 family (gpt-5, gpt-5-codex, gpt-5.1, gpt-5.4, …) rejects any
# temperature != 1. Anthropic went further: Opus 4.7+ and the Fable
# family removed sampling parameters ENTIRELY — sending temperature,
# top_p, or top_k returns HTTP 400. Older Claude models (Opus ≤4.6,
# Sonnet, Haiku) still accept them. Rather than track per-version
# compat tables at every call site, we drop the offending params for
# those families here and let the provider use its defaults — callers
# keep their ``temperature=`` arguments for everything else.

_ANTHROPIC_SAMPLING_REMOVED_PREFIXES = ("claude-fable", "claude-opus-4-7", "claude-opus-4-8", "claude-opus-4-9", "claude-opus-5", "claude-sonnet-5")  # arch:deterministic — per-family API constraint (provider returns 400 on sampling params; Sonnet 5 / Opus 5 / Opus 5.5 / Sonnet 5.5 / Fable 5.1 reject non-default values — platform.claude.com thinking page, 2026-10-03), not tunable strategy


def _bare_model_name(model: str) -> str:
    """Lowercased model name with any LiteLLM routing prefix stripped."""
    return model.split("/", 1)[-1].lower() if model else ""


def _anthropic_sampling_removed(model: str) -> bool:
    """True for Anthropic families that 400 on ANY sampling parameter.

    Covers Fable + Opus 4.7/4.8 (and, defensively, a future 4.9 — the
    removal is one-way per Anthropic's migration guide; the cost of a
    false positive is a harmlessly-dropped param, the cost of a false
    negative is a hard 400 on every call). Matches with or without the
    ``anthropic/`` routing prefix.
    """
    return _bare_model_name(model).startswith(_ANTHROPIC_SAMPLING_REMOVED_PREFIXES)


def _model_strips_temperature(model: str) -> bool:
    """True when this model family rejects a caller-supplied temperature.

    Matches OpenAI's GPT-5 family AND the Anthropic sampling-removed
    families, regardless of LiteLLM routing prefix (``openai/gpt-5.4``,
    ``anthropic/claude-opus-4-8``, bare names).
    """
    if not model:
        return False
    return _openai_reasoning_line(model) or _anthropic_sampling_removed(model)


_OPENAI_SAMPLING_REMOVED_MAJOR = 5  # arch:deterministic — the GPT-5 line and everything after it (gpt-6-astra, 2026-09-07) reject temperature != 1; a per-family API constraint


def _openai_reasoning_line(model: str) -> bool:
    """True for ``gpt-<major>…`` with major >= 5 — the reasoning line that
    rejects sampling parameters. Written against the MAJOR rather than
    ``startswith("gpt-5")`` on 2026-09-07, when GPT-6 Astra arrived and the
    old prefix would have sent it a temperature and taken a 400 on every
    call. A false positive costs a harmlessly-dropped param."""
    name = _bare_model_name(model)
    if not name.startswith("gpt-"):
        return False
    major = name[4:].split(".")[0].split("-")[0]
    return major.isdigit() and int(major) >= _OPENAI_SAMPLING_REMOVED_MAJOR


_OPENAI_RESPONSES_ROUTE_MAJOR = 6  # arch:deterministic — litellm 1.94.1's GPT-5 config (`"gpt-5" in model`) never fires for a 6.x id; the bridge is reached by the responses/ prefix instead. Re-measured 2026-09-15 on 1.101.0: it now bridges `gpt-6*` natively, AND `responses_api_bridge_check` still takes the prefix branch first — so the rewrite is the version-independent route and never double-routes. Keep it.


def _litellm_target(model: str, *, has_tools: bool = False) -> str:
    """The model string handed to litellm. Identity for everything except an
    OpenAI/Azure ``gpt-<major>`` id with major >= 6, which is routed through
    litellm's Responses-API bridge as ``<provider>/responses/<name>``.

    Measured 2026-09-07 on gpt-6-astra: on /v1/chat/completions it rejects
    ``max_tokens`` ("use max_completion_tokens") and refuses function tools
    ("use /v1/responses"), and litellm's own gpt-5.4+ bridge gate is keyed
    on ``"gpt-5" in model`` so it never fires for it. Through the prefix
    (``responses_api_bridge_check`` in litellm/main.py honours it for any
    model) plain, tools, ``max_tokens`` and streaming all worked. Internal to
    the litellm call only: cost, health and routing labels keep the name the
    user chose.
    """
    if not model:
        return model
    # LiteLLM's ollama completion adapter renders tool instructions as text.
    # Its chat adapter sends native tools to /api/chat and parses tool_calls.
    # Keep the public model identity/base/context handling unchanged; only the
    # transport target changes for rounds which actually carry tool schemas.
    if has_tools and model.startswith("ollama/"):
        return "ollama_chat/" + model.split("/", 1)[1]
    prefix = model.split("/", 1)[0].lower() if "/" in model else ""
    if prefix not in _OPENAI_BRIDGE_ROUTING_PREFIXES:
        return model
    rest = model.split("/", 1)[-1]
    if rest.lower().startswith("responses/"):
        return model
    name = rest.lower()
    if not name.startswith("gpt-"):
        return model
    major = name[4:].split(".")[0].split("-")[0]
    if not (major.isdigit() and int(major) >= _OPENAI_RESPONSES_ROUTE_MAJOR):
        return model
    return f"{prefix or 'openai'}/responses/{rest}"


_ADAPTIVE_THINKING_PREFIXES = ("claude-fable", "claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8", "claude-opus-4-9", "claude-opus-5", "claude-sonnet-5", "claude-sonnet-4-6")  # arch:deterministic — per-family API capability (adaptive thinking supported on Fable + Opus 4.6+ incl. Opus 5/5.5 + Sonnet 5/4.6 only), not tunable strategy


def _supports_adaptive_thinking(model: str) -> bool:
    """True for Anthropic families that support ``thinking: {type: "adaptive"}``.

    Fable + Opus 4.6/4.7/4.8 (+ defensive 4.9) + Sonnet 5 + Sonnet 4.6
    (on Sonnet 5, adaptive is also the API default). Haiku 4.5 and
    every pre-4.6 model do NOT — sending adaptive thinking there is an API
    error, so ``_strip_unsupported_params`` removes the param for them
    (covers the fallback-model transition where an Anthropic primary fails
    over to e.g. a GPT-5 fallback).
    """
    return _bare_model_name(model).startswith(_ADAPTIVE_THINKING_PREFIXES)


_STRUCTURED_OUTPUT_PREFIXES = ("claude-fable", "claude-opus-4-1", "claude-opus-4-5", "claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8", "claude-opus-4-9", "claude-opus-5", "claude-sonnet-5", "claude-sonnet-4-6", "claude-haiku-4-5")  # arch:deterministic — per-family API capability (GA structured outputs via output_config.format), not tunable strategy


def _supports_structured_outputs(model: str) -> bool:
    """True for Anthropic families that support GA structured outputs.

    Structured outputs (``output_config: {format: {type: "json_schema",
    schema: ...}}``) is GA on Fable 5, Opus 4.8/4.7/4.6 (+ defensive 4.9),
    Sonnet 5, Sonnet 4.6, Haiku 4.5 and legacy Opus 4.5/4.1 — NO beta header needed.
    Everything else (GPT-5, Ollama, pre-4.5 Anthropic) gets the format
    block stripped by ``_strip_unsupported_params`` (rule 4) so the
    fallback-model transition can never 400 on an unsupported param.

    Note this is a SUPERSET of the adaptive-thinking families (Haiku 4.5
    supports structured outputs but not adaptive thinking), which is why
    rule 4 exists separately from rule 2's thinking-implied drop.
    """
    return _bare_model_name(model).startswith(_STRUCTURED_OUTPUT_PREFIXES)


# Gemini 3.x (gemini-3.5-flash, gemini-3.1-pro, …) think by DEFAULT, and the
# thinking tokens count against ``max_tokens`` — so a small budget is entirely
# consumed by thinking and the visible content comes back EMPTY. Live-verified
# 2026-07-03: gemini-3.5-flash returns "" at max_tokens=20 (all 16 output
# tokens spent thinking) but the real answer at max_tokens=200. We floor the
# effective budget for the gemini family so thinking always has headroom for
# an actual answer. ``max_tokens`` is a CEILING not a target, so the floor is
# harmless on gemini-3.1-flash-lite (which barely thinks — verified it returns
# content in 4 tokens at max_tokens=20). This is a provider-API-compatibility
# fact (thinking is on by default and unbudgeted through litellm 1.83.7), not
# tunable strategy — hence a constant, mirroring the Anthropic family gates.
_GEMINI_MIN_MAX_TOKENS = 768  # arch:deterministic — gemini 3.x thinking consumes max_tokens; floor prevents empty output


def _floor_gemini_max_tokens(model: str, max_tokens: int) -> int:
    """Raise a too-small ``max_tokens`` to the gemini floor for gemini-family
    models. No-op for every other provider and for budgets already ≥ floor."""
    if max_tokens < _GEMINI_MIN_MAX_TOKENS and _bare_model_name(model).startswith("gemini"):
        return _GEMINI_MIN_MAX_TOKENS
    return max_tokens


# JSON-schema keywords Anthropic's structured-outputs API rejects. The
# official SDKs strip these client-side and validate locally; we mirror
# that posture so a call site's schema detail can never produce a hard
# 400. Callers' defensive parsers remain the enforcement layer for the
# stripped constraints (they already were, pre-P2).
_UNSUPPORTED_SCHEMA_KEYS = frozenset({  # arch:deterministic — Anthropic structured-outputs schema constraint surface, not strategy
    "minLength", "maxLength", "pattern",
    "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
    "minItems", "maxItems", "uniqueItems", "contains", "minContains", "maxContains",
    "minProperties", "maxProperties", "patternProperties", "propertyNames",
    "default",
})


def _sanitize_json_schema(schema: dict) -> dict:
    """Return a copy of ``schema`` conforming to Anthropic's structured-
    outputs constraints: unsupported constraint keywords stripped and
    ``additionalProperties: false`` forced on every object node (the API
    REQUIRES it; ``true`` or a sub-schema there is a hard 400).

    Structure-aware walk: keys under ``properties`` / ``$defs`` /
    ``definitions`` are PROPERTY NAMES, not schema keywords — a property
    literally named ``"default"`` or ``"pattern"`` is never stripped.
    Input is never mutated.
    """

    def walk(node: object, *, is_schema: bool) -> object:
        if isinstance(node, list):
            return [walk(x, is_schema=is_schema) for x in node]
        if not isinstance(node, dict):
            return node
        if not is_schema:
            # name → schema map (properties / $defs): keys are names.
            return {k: walk(v, is_schema=True) for k, v in node.items()}
        out: dict = {}
        for k, v in node.items():
            if k in _UNSUPPORTED_SCHEMA_KEYS:
                continue
            if k in ("properties", "$defs", "definitions"):
                out[k] = walk(v, is_schema=False)
            elif k in ("items", "additionalItems", "not", "if", "then", "else",
                       "anyOf", "allOf", "oneOf", "prefixItems"):
                out[k] = walk(v, is_schema=True)
            else:
                out[k] = v
        if out.get("type") == "object" or "properties" in out:
            out["additionalProperties"] = False
        return out

    result = walk(schema, is_schema=True)
    return result if isinstance(result, dict) else {}


# Effort values the INSTALLED litellm (1.83.7) accepts in output_config.
# That version predates "xhigh" (rejects it with ValueError) and gates
# "max" to Opus 4.6 only. We clamp rather than crash; revisit on the next
# litellm upgrade — xhigh is the best setting for Fable/Opus-4.7+ agentic
# work per Anthropic's guidance.
_LITELLM_SAFE_EFFORTS = ("low", "medium", "high")  # arch:deterministic — installed-litellm validation surface, not strategy


def _clamp_effort_for_litellm(model: str, effort: str) -> str | None:
    """Clamp an effort value to what the installed litellm will accept.

    ``xhigh`` → ``high`` (litellm 1.83.7 whitelist predates it). ``max`` →
    kept only for Opus 4.6 (litellm gates it there), else ``high``. Unknown
    values → None (omit the param entirely — provider default is high).
    """
    eff = (effort or "").strip().lower()
    if eff in _LITELLM_SAFE_EFFORTS:
        return eff
    if eff == "xhigh":
        return "high"
    if eff == "max":
        return "max" if "opus-4-6" in _bare_model_name(model) else "high"
    return None


# OpenAI GPT-5.4+ models (gpt-5.4, gpt-5.5, gpt-5.6-terra, …) run with
# reasoning ON by server default and REJECT function tools on
# /v1/chat/completions ("Function tools with reasoning_effort are not
# supported … use /v1/responses"). litellm 1.83.7 ships a Responses-API
# bridge for exactly this case (``responses_api_bridge_check`` in
# litellm/main.py) — but the bridge only fires when ``reasoning_effort``
# is EXPLICITLY present alongside ``tools``. We therefore inject it for
# this family whenever tools are in the call (rule 5 in
# ``_strip_unsupported_params``). The bridge supports both sync and
# async streaming (CustomStreamWrapper over the Responses event stream,
# verified in litellm/completion_extras/litellm_responses_transformation/
# handler.py), so the injection is safe on every tool-bearing path.
_OPENAI_BRIDGE_ROUTING_PREFIXES = ("", "openai", "azure")  # arch:deterministic — providers whose gpt-5.4+ calls litellm bridges to /v1/responses; bare gpt-* defaults to openai


def _openai_requires_responses_bridge(model: str) -> bool:
    """True for OpenAI/Azure gpt-5.4+ models that need the Responses bridge
    for function tools.

    Mirrors litellm's ``OpenAIGPT5Config.is_model_gpt_5_4_plus_model``
    version parse EXACTLY (name starts with ``gpt-5.``, first version
    component ≥ 4 — so ``gpt-5.6-terra`` → 6, ``gpt-5.4-mini`` → 4) so our
    gate and the bridge's gate can never disagree. That is also why
    ``gpt-6-astra`` is deliberately NOT matched (2026-09-07): 6.x reaches
    the Responses API through the ``responses/`` prefix (`_litellm_target`)
    in every litellm version, so no injection is needed there — under 1.94.1
    it would have sent a param the chat endpoint refuses, under 1.101.0
    (which bridges ``gpt-6*`` itself) it is simply redundant. The test pins
    the INVARIANTS (every model litellm bridges is injected-for or
    prefix-routed; we never inject for one it would not bridge), not
    equality with litellm's gate — that equality broke on the 1.101.0
    upgrade while the runtime stayed correct. Restricted to routing
    prefixes litellm maps to the openai/azure providers — an
    ``openrouter/openai/gpt-5.6`` call goes to a different provider whose
    bridge check litellm gates off, so we must not inject there either.
    """
    if not model:
        return False
    prefix = model.split("/", 1)[0].lower() if "/" in model else ""
    if prefix not in _OPENAI_BRIDGE_ROUTING_PREFIXES:
        return False
    name = _bare_model_name(model)
    if not name.startswith("gpt-5."):
        return False
    try:
        return int(name.replace("gpt-5.", "").split("-")[0].split(".")[0]) >= 4
    except (ValueError, IndexError):
        return False


def call_effort(model: str, thinking_cfg: dict | None, *, tools: bool) -> str:
    """The reasoning effort a call to ``model`` is SENT with, as this provider
    builds the call: the adaptive-thinking ``output_config.effort`` for a model
    family that takes it, the Responses-bridge ``reasoning_effort`` for an
    OpenAI gpt-5.4+ call carrying tools, else ``""`` — no effort parameter,
    so the provider's own default applies or the model has none.

    For surfaces that show the effort (the skills deck, 2026-10-28). It reads
    the same predicates the call path does (``_supports_adaptive_thinking``,
    ``_clamp_effort_for_litellm``, ``_openai_requires_responses_bridge``,
    ``_openai_reasoning_effort_value``), so the number shown is the number
    sent; a test pins the two together.
    """
    cfg = thinking_cfg if isinstance(thinking_cfg, dict) else None
    if cfg and cfg.get("enabled") and _supports_adaptive_thinking(model):
        return _clamp_effort_for_litellm(model, str(cfg.get("effort") or "")) or ""
    if tools and _openai_requires_responses_bridge(model):
        return _openai_reasoning_effort_value(cfg)
    return ""


def effort_options(model: str) -> list[str]:
    """Only overrides this adapter can send unchanged, including tool-free replies."""
    if _supports_adaptive_thinking(model):
        return [effort for effort in (*_LITELLM_SAFE_EFFORTS, "max")
                if _clamp_effort_for_litellm(model, effort) == effort]
    if _openai_requires_responses_bridge(model):
        return list(_LITELLM_SAFE_EFFORTS)
    return []


_SKILL_EFFORT: contextvars.ContextVar[tuple[str, str] | None] = contextvars.ContextVar(
    "agntspace_skill_effort", default=None,
)


@contextmanager
def skill_effort_scope(model: str, effort: str | None):
    """Bind an override to this run's resolved model; never mutate a shared provider.

    Other models used by tools retain their defaults. Nested scopes restore
    the outer choice even on cancellation. An empty choice uses defaults.
    """
    if effort and effort not in effort_options(model):
        raise ValueError(f"Effort {effort!r} is not supported for {model}. Choose the model default or another model.")
    token = _SKILL_EFFORT.set((model, effort) if effort else None)
    try:
        yield
    finally:
        _SKILL_EFFORT.reset(token)


def _apply_skill_effort(model: str, kwargs: dict, *, fallback_of: str = "") -> dict:
    choice = _SKILL_EFFORT.get()
    if choice is None or choice[0] not in (model, fallback_of):
        return kwargs
    effort = choice[1]
    if effort not in effort_options(model):
        raise LLMError(
            f"Effort {effort!r} is not supported for {model}. Retry with the model default or another model.",
            model=model,
        )
    out = dict(kwargs)
    out.pop("reasoning_effort", None)
    out.pop("thinking", None)
    output_config = dict(out.pop("output_config", None) or {})
    output_config.pop("effort", None)
    if _supports_adaptive_thinking(model):
        out["thinking"] = {"type": "adaptive"}
        output_config["effort"] = effort
    else:
        # Explicit effort also applies to the final, tool-free reply.
        out["reasoning_effort"] = effort
    if output_config:
        out["output_config"] = output_config
    return out


def _openai_reasoning_effort_value(thinking_cfg: dict | None) -> str:
    """The ``reasoning_effort`` value to inject for the gpt-5.4+ tools bridge.

    Derived from the models.yaml ``thinking`` block's ``effort`` (the same
    knob that drives Anthropic adaptive thinking), clamped to the values
    OpenAI accepts on every reasoning model (low/medium/high; the
    Anthropic-flavored xhigh/max clamp to high). Defaults to ``"medium"``
    when unset/unknown — a value MUST always be returned because the
    litellm bridge only fires when the param is present; omitting it means
    the call hard-fails on /v1/chat/completions.

    Note this deliberately ignores ``thinking.enabled``: that flag gates
    the ANTHROPIC adaptive-thinking opt-in, while gpt-5.4+ reasoning is on
    by server default and cannot be disabled on tool calls — the param
    here is routing, not an opt-in.
    """
    eff = ""
    if isinstance(thinking_cfg, dict):
        eff = str(thinking_cfg.get("effort") or "").strip().lower()
    if eff in _LITELLM_SAFE_EFFORTS:
        return eff
    if eff in ("xhigh", "max"):
        return "high"
    return "medium"


def _strip_unsupported_params(
    model: str,
    kwargs: dict,
    *,
    openai_reasoning_effort: str = "medium",
) -> dict:
    """Return a copy of ``kwargs`` with params the model family rejects removed.

    Five rules, applied per the ACTUAL target model (so the fallback-model
    path re-strips correctly when the provider fails over):

    1. ``temperature`` dropped for GPT-5 + Anthropic Fable/Opus-4.7+ models;
       ``top_p``/``top_k`` also dropped for the Anthropic families (which
       400 on any sampling parameter).
    2. ``thinking`` + ``output_config`` dropped when the target model does
       NOT support adaptive thinking (e.g. Anthropic primary → GPT-5
       fallback, or a Haiku-mapped tier).
    3. When ``thinking`` IS active, sampling params are dropped regardless
       of family — the API rejects temperature/top_p/top_k alongside
       extended/adaptive thinking even on models that otherwise accept them
       (Sonnet 4.6, Opus 4.6).
    4. ``output_config.format`` (structured outputs, P2) dropped when the
       target model family doesn't support structured outputs. Distinct
       from rule 2 because output_config can carry ``format`` WITHOUT
       thinking (Haiku 4.5 supports structured outputs but not adaptive
       thinking) — a Haiku-origin schema call falling back to GPT-5 must
       lose the format block even though rule 2 never fires. ``effort`` is
       preserved when it survives independently; output_config is dropped
       entirely when format was its only key.
    5. ``reasoning_effort`` added/removed SYMMETRICALLY for the OpenAI
       gpt-5.4+ Responses-API bridge (see
       ``_openai_requires_responses_bridge``). When the target is a
       gpt-5.4+ OpenAI/Azure model AND the call carries function tools,
       ``reasoning_effort`` MUST be present or the call 400s on
       /v1/chat/completions — inject ``openai_reasoning_effort`` (the
       caller threads the models.yaml thinking effort; "medium" default).
       When the target is anything else, ``reasoning_effort`` MUST be
       absent — litellm 1.83.7 maps it to ``budget_tokens`` for Anthropic
       models its ``_is_claude_4_6_model`` doesn't recognize (Fable, Opus
       4.7/4.8), a hard 400. Keying off ``kwargs["tools"]`` (not the
       calling method) means every tool-bearing path — complete_with_tools,
       any future streaming-with-tools — and both failover directions
       (OpenAI→Anthropic removes; Anthropic→OpenAI adds) are covered by
       this one seam.

    Returns the same dict when nothing needs stripping (cheap happy path).
    """
    drop: list[str] = []
    if "temperature" in kwargs and _model_strips_temperature(model):
        drop.append("temperature")
    if _anthropic_sampling_removed(model):
        drop.extend(key for key in ("top_p", "top_k") if key in kwargs)
    if kwargs.get("thinking"):
        if _supports_adaptive_thinking(model):
            # Thinking-mode sampling constraint (rule 3).
            drop.extend(key for key in ("temperature", "top_p", "top_k") if key in kwargs and key not in drop)
        else:
            # Target can't think adaptively (rule 2) — e.g. fallback model.
            drop.extend(key for key in ("thinking", "output_config") if key in kwargs)
    # Rule 4: structured-outputs format block for non-supporting targets.
    _oc = kwargs.get("output_config")
    needs_format_strip = (
        isinstance(_oc, dict)
        and "format" in _oc
        and "output_config" not in drop
        and not _supports_structured_outputs(model)
    )
    # Rule 5: OpenAI gpt-5.4+ Responses-bridge param — symmetric add/remove.
    _is_bridge_target = _openai_requires_responses_bridge(model)
    needs_reasoning_effort = (
        _is_bridge_target
        and bool(kwargs.get("tools"))
        and "reasoning_effort" not in kwargs
    )
    if "reasoning_effort" in kwargs and not _is_bridge_target:
        drop.append("reasoning_effort")
    if not drop and not needs_format_strip and not needs_reasoning_effort:
        return kwargs
    out = dict(kwargs)
    for key in drop:
        out.pop(key, None)
    if needs_format_strip and isinstance(out.get("output_config"), dict):
        trimmed = {k: v for k, v in out["output_config"].items() if k != "format"}
        if trimmed:
            out["output_config"] = trimmed
        else:
            out.pop("output_config", None)
    if needs_reasoning_effort:
        out["reasoning_effort"] = openai_reasoning_effort
    return out


def _classify_error(exc: Exception, model: str) -> LLMError:
    """Turn a litellm/provider exception into a user-facing LLMError."""
    raw = str(exc)
    provider = model.split("/")[0] if "/" in model else "unknown"

    for pattern, reason, retryable, provider_wide in _ERROR_PATTERNS:
        if pattern.search(raw):
            return LLMError(
                reason, provider=provider, model=model, original=exc,
                retryable=retryable, provider_wide=provider_wide,
            )

    # Fallback: include a trimmed version of the raw error. Unclassified
    # stays provider-wide (pause and retry when a probe succeeds) so a novel
    # transient wording is not dead-lettered. Known per-request rows above
    # opt out explicitly.
    short = raw[:200].strip()
    return LLMError(
        f"LLM request failed: {short}", provider=provider, model=model,
        original=exc, retryable=False, provider_wide=True,
    )


# arch:deterministic — single rate-limit detection regex, mirrors the
# canonical 429 pattern in _ERROR_PATTERNS. Centralized so the pool's
# 429 path and the classifier can't drift apart.
_RATE_LIMIT_RE = re.compile(r"rate.?limit|too many requests|429", re.I)


def _is_rate_limit_error(err: LLMError, exc: Exception) -> bool:
    """Return True iff the error indicates a 429-class rate limit.

    Checks BOTH the classified reason text AND the raw exception message
    so we catch (a) the pre-classified case (reason starts with "Rate
    limited") and (b) edge cases where the classifier fell through to
    the generic "LLM request failed: ..." reason but the underlying
    exception still mentions rate-limit / 429 / "too many requests".
    """
    try:
        if _RATE_LIMIT_RE.search(err.reason or ""):
            return True
    except Exception:  # noqa: BLE001 — defensive against malformed err
        pass
    try:
        return bool(_RATE_LIMIT_RE.search(str(exc)))
    except Exception:  # noqa: BLE001
        return False


def _extract_retry_after(exc: Exception) -> float | None:
    """Best-effort Retry-After extraction from a LiteLLM/HTTPX exception.

    Returns the value as a float (seconds) when found, ``None`` otherwise.
    Defensive at every layer — provider exception shapes vary wildly and
    a missing header is the common case, not an error.

    Looks at, in order:
      1. ``exc.response.headers["retry-after"]`` (HTTPX shape)
      2. ``exc.headers["retry-after"]`` (some LiteLLM wrappers)
      3. Embedded "retry after Ns" / "try again in Ns" patterns in the
         exception message text (provider-specific human-readable hints)
    """
    # Path 1 — response.headers
    response = getattr(exc, "response", None)
    if response is not None:
        headers = getattr(response, "headers", None)
        if headers is not None:
            try:
                value = headers.get("retry-after") or headers.get("Retry-After")
                if value is not None:
                    return float(value)
            except Exception:  # noqa: BLE001
                pass
    # Path 2 — direct .headers attribute
    headers = getattr(exc, "headers", None)
    if headers is not None:
        try:
            value = headers.get("retry-after") or headers.get("Retry-After")
            if value is not None:
                return float(value)
        except Exception:  # noqa: BLE001
            pass
    # Path 3 — provider error text patterns
    try:
        text = str(exc)
        m = re.search(r"retry.{0,8}after[^\d]*(\d+(?:\.\d+)?)", text, re.I)
        if m:
            return float(m.group(1))
        m = re.search(r"try again in\s+(\d+(?:\.\d+)?)\s*(?:s|sec|seconds)?", text, re.I)
        if m:
            return float(m.group(1))
    except Exception:  # noqa: BLE001
        pass
    return None


# ── cache token extraction ───────────────────────────────────────────────


def _extract_cache_tokens(resp) -> tuple[int, int]:
    """Extract cache read/write token counts from a LiteLLM response.

    LiteLLM passes through provider-specific usage fields:
    - Anthropic: usage.cache_read_input_tokens, usage.cache_creation_input_tokens
    - OpenAI: usage.prompt_tokens_details.cached_tokens
    Returns (cache_read, cache_write).
    """
    cache_read = 0
    cache_write = 0
    usage = getattr(resp, "usage", None)
    if not usage:
        return 0, 0

    # Anthropic style (LiteLLM passes these through on Claude models)
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
    cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0

    # OpenAI style (prompt_tokens_details.cached_tokens)
    if not cache_read:
        details = getattr(usage, "prompt_tokens_details", None)
        if details:
            cache_read = getattr(details, "cached_tokens", 0) or 0

    return cache_read, cache_write


def _extract_provider_cost(resp) -> float | None:
    """Use LiteLLM's built-in cost calculator for exact pricing.

    LiteLLM maintains an auto-updated pricing database for 100+ providers.
    This is more accurate than any manually-maintained YAML because it tracks
    price changes, tiered pricing (>200K tokens), and provider-specific
    discounts.  Returns None on failure so the caller falls back to YAML.
    """
    try:
        cost = litellm.completion_cost(completion_response=resp)
        return float(cost) if cost and cost > 0 else None
    except Exception:
        return None


# ── retry config ─────────────────────────────────────────────────────────

MAX_RETRIES = 3
RETRY_BASE_DELAY = 1.0  # seconds, doubles each retry (1s, 2s, 4s)
RETRY_MAX_DELAY = 8.0

# HTTP-level timeout injected into every litellm.acompletion() call.
# LiteLLM forwards this to httpx.Timeout, which interrupts at the socket
# read — unlike asyncio.wait_for which only sends CancelledError and
# depends on the coroutine honoring it. Deliberately slightly shorter
# than the WorkflowSupervisor step timeout (240s) so an LLM hang fails
# at this layer first (clean retryable error) rather than as a step-
# level timeout (more opaque). Callers can override by passing
# ``timeout=`` explicitly to ``complete()`` / ``complete_with_tools()``.
HTTP_TIMEOUT_SECONDS = 180.0

# Locally-served models are the SAME wall clock spent differently: inference
# latency, not network hang. 180s is a cloud-shaped number — measured
# 2026-09-11 on the owner's 16GB box, an honest local turn took 130s plain and
# 242s with tools, i.e. the budget above was the failure, not the model. A
# local call costs no money, so waiting is cheap and cutting it short is not.
# Keep the documented invariant (HTTP budget < the step budget that wraps it,
# so an LLM hang surfaces here as a clean retryable error) by raising BOTH
# together: see ``LOCAL_STEP_TIMEOUT_SECONDS`` in agent/supervisor.py.
LOCAL_HTTP_TIMEOUT_SECONDS = 600.0


def http_timeout_for(model: str | None) -> float:
    """The HTTP budget for one call to ``model``.

    Keyed on the ``ollama/`` prefix, the same discriminator
    ``_effective_api_base`` and ``_ollama_kwargs`` already use — a model
    string that reaches here without its prefix is mis-routed at those two
    sites long before the timeout matters.
    """
    return (
        LOCAL_HTTP_TIMEOUT_SECONDS
        if str(model or "").startswith("ollama/")
        else HTTP_TIMEOUT_SECONDS
    )

# B1 — stable/volatile system-prompt boundary. The agent composes the system
# prompt as ``stable_prefix + SYSTEM_CACHE_BOUNDARY + volatile_suffix`` so
# ``_build_messages`` can wrap the Anthropic ``cache_control`` marker around the
# STABLE prefix ONLY (identical turn-to-turn → cache hits), with the per-turn
# volatile suffix (Current Time, Relevant Memories) in a separate uncached
# block. Non-Anthropic providers strip the marker → byte-identical content.
# Null bytes make it impossible to collide with real prompt text; the split is
# first-occurrence-only. Absent (no volatile suffix), behavior is unchanged.
SYSTEM_CACHE_BOUNDARY = "\x00\x00__AGNT_STABLE_VOLATILE_BOUNDARY__\x00\x00"


def _message_has_image(messages: list) -> bool:
    """True when any message carries an image part."""
    for message in messages:
        content = getattr(message, "content", None)
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict) and part.get("type") in ("image_url", "image"):
                return True
    return False


class UniversalProvider(LLMProvider):
    """LLM provider using LiteLLM — works with any provider.

    Supports:
    - Automatic retry with exponential backoff for transient errors
    - Optional failover to a fallback model on persistent failure
    """

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        api_base: str | None = None,
        fallback_model: str | None = None,
        fallback_api_key: str | None = None,
        *,
        credential_pool: object | None = None,
        provider_name: str = "",
        keep_alive: str | int = "10m",
        vision_model: str | None = None,
        vision_unavailable_reason: str = "",
        thinking_config: dict | None = None,
        structured_outputs_config: dict | None = None,
        ollama_context: ContextPolicy | None = None,
        ollama_readiness: ReadinessPolicy | None = None,
    ) -> None:
        self._model = model
        # Local context sizing (``models.yaml -> ollama.context``, read by the
        # factory). No-op for cloud providers.
        self._ollama_context: ContextPolicy = ollama_context or DEFAULT_POLICY
        # Load-before-ask and the first-response deadline
        # (``models.yaml -> ollama.readiness``, llm/ollama_readiness.py).
        self._ollama_readiness: ReadinessPolicy = ollama_readiness or DEFAULT_READINESS
        self._api_key = api_key
        self._api_base = api_base
        self._fallback_model = fallback_model
        self._fallback_api_key = fallback_api_key
        # Vision routing (2026-05-29). When set (local mode, active chat model
        # is text-only), `complete_vision` routes image calls to this
        # vision-capable model instead of the blind active model. None means
        # "use the active model" — cloud default models are vision-capable, and
        # an already-vision-capable local model needs no routing. Resolved by
        # the factory; see _resolve_ollama_vision_model.
        self._vision_model: str | None = vision_model
        # When set (active model is text-only AND no vision model is
        # available), complete_vision raises VisionUnavailableError carrying
        # this actionable message instead of sending the image to a blind
        # model that fabricates a refusal. Empty = no special handling.
        self._vision_unavailable_reason: str = vision_unavailable_reason
        self._healthy = True
        self._last_error: str = ""
        # Optional rate-limit-aware credential rotation. When None, the
        # provider behaves identically to the pre-pool single-credential
        # path. ``provider_name`` is the pool registration key (e.g.
        # "anthropic", "openai") — empty disables pool consultation even
        # when pool is set, so single-key construction stays backward-
        # compatible. See infra/credential_pool.py for the pool API.
        self._credential_pool: object | None = credential_pool
        self._provider_name: str = provider_name
        # 2026-05-11 night-5h — Ollama keep_alive (how long Ollama keeps
        # the model loaded after a request). Read from
        # ``models.yaml -> ollama.keep_alive`` via the factory; default
        # ``"10m"`` preserves backward-compat for direct construction.
        # No-op for cloud providers.
        self._keep_alive: str | int = keep_alive
        # 2026-06-10 (Fable-era P1) — adaptive thinking. Read from
        # ``models.yaml -> thinking`` via the factory. Shape:
        # ``{"enabled": bool, "effort": "low"|"medium"|"high"|"xhigh"|"max"}``.
        # When enabled, every call to an adaptive-capable Anthropic model
        # (Fable / Opus 4.6+ / Sonnet 4.6) gets ``thinking: {type:
        # "adaptive"}`` + ``output_config.effort``. Models outside that
        # family (Haiku, GPT-5, Ollama) are untouched — the family gate IS
        # the per-tier strategy, since the fast tier maps to Haiku in every
        # profile. ``None`` (direct construction / missing YAML) = legacy
        # no-thinking behavior, byte-identical to pre-P1.
        self._thinking_config: dict | None = thinking_config
        # 2026-06-10 (Fable-era P2) — structured outputs. Read from
        # ``models.yaml -> structured_outputs`` via the factory. Shape:
        # ``{"enabled": bool}``. DELIBERATE ASYMMETRY vs thinking_config:
        # ``None`` (direct construction / missing YAML) means ENABLED, not
        # disabled — structured outputs only fires when a caller explicitly
        # passes ``response_schema=`` to complete(), so the per-call opt-in
        # IS the gate; the YAML knob is the emergency kill switch (flip
        # ``enabled: false`` and every call site degrades to its defensive
        # parser without a code change). Thinking, by contrast, injects
        # globally on every call and must default OFF when unconfigured.
        self._structured_outputs_config: dict | None = structured_outputs_config

    def _structured_output_format(
        self, effective_model: str, response_schema: dict | None
    ) -> dict | None:
        """The ``output_config.format`` block for this call — None when N/A.

        Returns ``{"type": "json_schema", "schema": <sanitized>}`` iff
        (a) the caller passed a dict schema, (b) the kill switch isn't
        flipped, and (c) the target family supports GA structured outputs.
        When None, the caller's defensive parser remains the enforcement
        layer (local mode, GPT-5 fallback, pre-4.5 Anthropic) — parsers
        are NEVER deleted, only bypassed-by-success on the enforced path.

        litellm 1.83.7 note: ``_apply_output_config`` in litellm's
        anthropic transform passes the WHOLE output_config dict through
        verbatim (only ``effort`` is validated), so the format block rides
        the same production-proven path P1's effort already uses. Do NOT
        switch to litellm's ``response_format`` mapping — that path emits
        the DEPRECATED top-level ``output_format`` param.
        """
        if not response_schema or not isinstance(response_schema, dict):
            return None
        cfg = getattr(self, "_structured_outputs_config", None)
        if isinstance(cfg, dict) and cfg.get("enabled") is False:
            return None  # kill switch
        if not _supports_structured_outputs(effective_model):
            return None
        return {"type": "json_schema", "schema": _sanitize_json_schema(response_schema)}

    def _thinking_kwargs(self, effective_model: str) -> dict:
        """Adaptive-thinking kwargs for this call — empty when not applicable.

        Returns ``{"thinking": {"type": "adaptive"}, "output_config":
        {"effort": ...}}`` iff (a) a thinking config is set and enabled, and
        (b) the target model family supports adaptive thinking. The effort
        value is clamped to what the installed litellm accepts (see
        ``_clamp_effort_for_litellm``); omitted entirely when it clamps to
        None (provider default is ``high``).

        NEVER use litellm's ``reasoning_effort`` kwarg instead of this —
        litellm 1.83.7 maps it to ``budget_tokens`` for any model its
        ``_is_claude_4_6_model`` doesn't recognize (Fable, Opus 4.7/4.8),
        which those models reject with HTTP 400. The direct ``thinking`` +
        ``output_config`` params pass through verbatim and are version-safe.

        ONE deliberate exception to that prohibition, scoped strictly to
        OpenAI: ``_strip_unsupported_params`` rule 5 injects
        ``reasoning_effort`` for OpenAI/Azure gpt-5.4+ targets carrying
        function tools — that family rejects tools on /v1/chat/completions
        and the explicit param is what triggers litellm's Responses-API
        bridge. Rule 5 also strips the param for every non-gpt-5.4+ target,
        so it can never reach an Anthropic model (the hazard above).
        """
        # Defensive read — tests that bypass __init__ via __new__ (and older
        # pickled providers) won't have the attribute; collapse to legacy.
        cfg = getattr(self, "_thinking_config", None)
        if not cfg or not isinstance(cfg, dict) or not cfg.get("enabled"):
            return {}
        if not _supports_adaptive_thinking(effective_model):
            return {}
        out: dict = {"thinking": {"type": "adaptive"}}
        effort = _clamp_effort_for_litellm(effective_model, str(cfg.get("effort") or ""))
        if effort:
            out["output_config"] = {"effort": effort}
        return out

    # ollama reloads the ENTIRE model (2-7s for a 9.5-10GB GPU model) whenever
    # the requested num_ctx differs from the resident context — same value is
    # 135ms, any change is a full reload (measured 2026-06-15). The old logic
    # set num_ctx to a continuous estimate of prompt length, so DIFFERENT
    # callers landed on DIFFERENT values: a foreground voice/chat turn (longer
    # prompt) and a background task (heartbeat, short ingest, memory) thrashed
    # the model back and forth — each handoff a full reload. In a multiplexed
    # deployment (web + worker + scheduler all calling the same Ollama) this
    # reloaded the model on most turns.
    #
    # The fix is a GLOBAL floor: every local call ≤ the floor uses the SAME
    # num_ctx, so chat + voice + short background tasks share one resident
    # context and never evict each other. A larger prompt bumps to a higher
    # bucket. That is not rare: a local chat turn with its tools passes the
    # floor (9,269 prompt tokens, measured 2026-12-22), so smaller calls then
    # use the larger context already loaded (llm/ollama_readiness.py).
    # Floor is 8192 (qwen2.5:14b @ 8192 ≈ 10GB; co-resident with bge-m3 on a
    # 16GB GPU with headroom). Buckets round UP only, never starving the prompt.
    _OLLAMA_NUM_CTX_FLOOR = 8192  # arch:deterministic — shared resident ctx for chat/voice/short tasks
    _OLLAMA_NUM_CTX_BUCKETS = (8192, 16384, 32768)  # arch:deterministic — reload-thrash fix; ollama reloads on ANY num_ctx change
    # One image's encoder budget. Receipt prompts travel as list content
    # (`{"type": "text"}` plus an image part); counting only string messages
    # left that prompt at the 8192 floor and Ollama rejected the call.
    _OLLAMA_IMAGE_TOKEN_ALLOWANCE = 1024  # arch:deterministic — image encoder budget, not a quality threshold
    # A receipt (or any image call) must not pin a second model beside the
    # resident chat model. "2m" lets the vision model leave memory so chat
    # can load again. Chat text calls keep the configured keep_alive.
    _OLLAMA_VISION_KEEP_ALIVE = "2m"  # arch:deterministic — one image call on a shared GPU

    @staticmethod
    def _snap_num_ctx(estimated_tokens: int) -> int:
        """Round an estimated token count UP to the next stable num_ctx bucket.

        Floored at _OLLAMA_NUM_CTX_FLOOR so ALL callers (foreground voice/chat
        AND background worker/scheduler tasks) share one resident context —
        the only way to stop ollama reloading the model on every foreground/
        background handoff (see _OLLAMA_NUM_CTX_BUCKETS). Never returns LESS
        than the prompt needs; it only rounds up to a STABLE value.
        """
        for bucket in UniversalProvider._OLLAMA_NUM_CTX_BUCKETS:
            if estimated_tokens <= bucket:
                return bucket
        return UniversalProvider._OLLAMA_NUM_CTX_BUCKETS[-1]

    @staticmethod
    def _content_texts(content: object) -> list[str]:
        """Prompt text of one message, including multimodal text parts.

        Image payloads are not text. Counting a base64 ``image_url`` would
        pin every vision call at the top context bucket.
        """
        if isinstance(content, str):
            return [content]
        if not isinstance(content, list):
            return []
        texts: list[str] = []
        for part in content:
            if isinstance(part, str):
                texts.append(part)
            elif isinstance(part, dict):
                text = part.get("text")
                if isinstance(text, str):
                    texts.append(text)
        return texts

    @staticmethod
    def _content_image_count(content: object) -> int:
        if not isinstance(content, list):
            return 0
        return sum(
            1
            for part in content
            if isinstance(part, dict) and part.get("type") in ("image_url", "image")
        )

    @staticmethod
    def _ollama_kwargs(
        effective_model: str,
        msgs: list[dict],
        max_tokens: int,
        *,
        keep_alive: str | int = "10m",
        think: bool | None = False,
        tools: list[dict] | None = None,
        policy: ContextPolicy = DEFAULT_POLICY,
        fit_ceiling: int | None = None,
    ) -> dict:
        """P-α (2026-05-09): unified Ollama-specific kwargs for every public
        LLM call (complete, complete_with_tools, stream).

        Two parameters matter for local-mode performance:
        - ``num_ctx``: extends Ollama's 4096-token default when the prompt
          is longer. Pre-existing logic, but only complete() called it;
          stream() and complete_with_tools() silently truncated. Now all
          three paths are uniform.
        - ``keep_alive``: tells Ollama to keep the model loaded after this
          request (Ollama default is 5 min). Bumped to ``10m`` so
          heavy-vault conversations don't pay reload cost between turns.
          Combined with a stable system-prompt prefix (build_system_prompt
          reorder), this lets Ollama's KV-cache prefix matching reuse
          processed tokens across turns — the single biggest local-mode
          perf win available.

          2026-05-11 night-5h: now configurable per-provider via
          ``models.yaml -> ollama.keep_alive``. Accepts strings
          (``"60m"``, ``"24h"``, ``"30s"``) or ints (``-1`` for indefinite,
          ``0`` for unload-immediately). Default ``"10m"`` preserved as
          backward-compat for direct callers + existing tests.

        Returns empty dict for non-Ollama models; safely passed through
        ``**kwargs`` regardless.
        """
        if not effective_model.startswith("ollama/"):
            return {}
        out: dict = {"keep_alive": keep_alive}
        prompt_tokens = UniversalProvider._ollama_prompt_tokens(msgs, tools, policy)
        # ALWAYS set num_ctx (snapped to a stable bucket) — leaving it unset for
        # short prompts and explicit for long ones would itself flip the resident
        # context (unset==4096 vs explicit 8192), triggering the very reload we're
        # avoiding. Pinning every call to a bucket keeps consecutive turns warm.
        choice = choose_num_ctx(
            prompt_tokens=prompt_tokens,
            max_tokens=max_tokens,
            reserve=512,
            snap=UniversalProvider._snap_num_ctx,
            ceiling=fit_ceiling,
            policy=policy,
        )
        if choice.capped:
            log.info(
                "local context: %s capped at %d tokens to stay on the GPU "
                "(prompt about %d tokens, reply room %d)",
                effective_model, choice.num_ctx, prompt_tokens,
                choice.num_ctx - prompt_tokens - 512,
            )
        elif choice.spills:
            log.warning(
                "local context: %s needs %d tokens for a prompt of about %d; "
                "above %d the model does not fit the GPU and runs partly on the CPU",
                effective_model, choice.num_ctx, prompt_tokens, fit_ceiling,
            )
        out["num_ctx"] = choice.num_ctx
        # THINKING OFF by default for local models (2026-09-11).
        #
        # A reasoning model served by Ollama spends its generation budget on a
        # thinking block and can return NO visible content at all. Measured on
        # qwen3.6 with an identical prompt, only this field differing:
        #
        #   think default -> 300 tokens, 1,170 chars of thinking,
        #                    content EMPTY, 27.1 s
        #   think = False ->  11 tokens, a correct one-line answer, 1.3 s
        #
        # That empty content is exactly what the user reads as "The model
        # returned nothing". Locally the trade is not even close: thinking
        # costs twenty times the latency to produce nothing the user sees.
        # `think` is a TOP-LEVEL Ollama request field, not an `options` entry.
        # Pass think=None to leave the model's own default alone.
        if think is not None:
            out["think"] = bool(think)
        return out

    @staticmethod
    def _ollama_prompt_tokens(
        msgs: list[dict],
        tools: list[dict] | None,
        policy: ContextPolicy,
    ) -> int:
        """Estimated prompt tokens for an Ollama call: messages, images, tools.

        Uses the measured ratios in ``models.yaml -> ollama.context`` (see
        llm/ollama_context.py). The old flat three characters per token
        over-counted qwen by 40-57% and sent an 8,372-token chat prompt with a
        32,768 context, which did not fit the GPU. The context size and the
        first-response deadline both read this one estimate.
        """
        texts: list[str] = []
        image_count = 0
        for message in msgs:
            content = message.get("content", "")
            texts.extend(UniversalProvider._content_texts(content))
            image_count += UniversalProvider._content_image_count(content)
        if tools:
            # Native tools occupy the same context as messages. The module
            # budget alone can exceed 8K tokens before any history is added.
            import json

            texts.append(json.dumps(tools, ensure_ascii=False))
        return (
            sum(estimate_text_tokens(text, policy) for text in texts)
            + image_count * UniversalProvider._OLLAMA_IMAGE_TOKEN_ALLOWANCE
        )

    async def _ollama_call_kwargs(
        self,
        effective_model: str,
        msgs: list[dict],
        max_tokens: int,
        *,
        keep_alive: str | int,
        tools: list[dict] | None = None,
        stream: bool = False,
    ) -> dict:
        """``_ollama_kwargs`` with this provider's context policy and the
        largest context the model can use without leaving the GPU.

        Every LLM call to Ollama goes through here, so chat, tool rounds and
        background work size their context the same way. It also makes sure
        the model is loaded with that context before the request is sent, and
        for a streamed call (``stream=True``) sets ``timeout`` to a
        first-response deadline that fits the prompt (llm/ollama_readiness.py).
        """
        if not effective_model.startswith("ollama/"):
            return {}
        policy = getattr(self, "_ollama_context", DEFAULT_POLICY)
        ceiling = None
        if policy.gpu_fit:
            from agntspace.llm.factory import _gpu_total_vram_mb

            ceiling = await probe_fit_ceiling(
                effective_model.removeprefix("ollama/"),
                api_base=self._effective_api_base(effective_model) or OLLAMA_BASE,
                policy=policy,
                buckets=self._OLLAMA_NUM_CTX_BUCKETS,
                gpu_total_mb=_gpu_total_vram_mb,
            )
        out = self._ollama_kwargs(
            effective_model, msgs, max_tokens,
            keep_alive=keep_alive, tools=tools,
            policy=policy, fit_ceiling=ceiling,
        )
        readiness = getattr(self, "_ollama_readiness", DEFAULT_READINESS)
        num_ctx = out.get("num_ctx")
        # Loading needs the context the request will ask for; without one the
        # request itself decides how Ollama loads the model.
        if not readiness.enabled or not isinstance(num_ctx, int):
            return out
        bare = effective_model.removeprefix("ollama/")
        try:
            ready = await ollama_readiness.ensure_loaded(
                bare,
                api_base=self._effective_api_base(effective_model) or OLLAMA_BASE,
                num_ctx=num_ctx,
                keep_alive=keep_alive,
                timeout_s=readiness.load_timeout_s,
            )
        except ollama_readiness.LocalModelLoadTimeout as exc:
            raise LLMError(
                f"The local model {bare} did not finish loading within "
                f"{exc.seconds:.0f} seconds. The computer may be short of memory.",
                provider="ollama",
                model=effective_model,
                original=exc,
                retryable=True,
            ) from exc
        # A larger context may already be loaded; asking for the smaller one
        # would make Ollama reload the whole model.
        num_ctx = out["num_ctx"] = ready.num_ctx
        if stream:
            out["timeout"] = ollama_readiness.first_response_timeout(
                self._ollama_prompt_tokens(msgs, tools, policy),
                fits_gpu=ceiling is not None and num_ctx <= ceiling,
                policy=readiness,
                cap=LOCAL_HTTP_TIMEOUT_SECONDS,
            )
        return out

    def _effective_api_base(self, effective_model: str) -> str | None:
        """Return the api_base LiteLLM should use for this specific call.

        A provider built for cloud (anthropic/openai) carries no _api_base.
        But the ModelRouter's hybrid routing may hand back an `ollama/...`
        model on a per-call basis (background tier routed local). In that
        case we MUST set api_base to the local Ollama URL — otherwise
        LiteLLM's default ollama provider points at the wrong host.

        For any non-ollama model, return the configured `_api_base`
        (preserves existing behavior — None for cloud, custom for
        self-hosted).
        """
        if effective_model.startswith("ollama/"):
            return self._api_base or OLLAMA_BASE
        return self._api_base

    @property
    def model_name(self) -> str:
        """Currently active model identifier."""
        return self._model

    @property
    def healthy(self) -> bool:
        """Whether the last LLM call succeeded."""
        return self._healthy

    @property
    def last_error(self) -> str:
        """Last error message, empty if healthy."""
        return self._last_error

    async def prewarm_local_model(self, *, timeout: float = 30.0) -> dict:
        """P4.x (2026-05-16): pre-warm the Ollama model at boot.

        First chat turn after server restart pays the model-load cost
        (~5-10s for capable-tier qwen2.5:14b, longer for bigger). Sprint α
        bumped ``keep_alive`` to 60m default so MID-SESSION turns stay
        warm — but the boot cliff is still there.

        Fires a 1-token ping at boot to force Ollama to load + cache the
        model with the configured ``keep_alive``. Subsequent real chat
        turns hit the warm model.

        No-op for non-Ollama models (cloud providers manage their own
        warmup; pre-warm would just burn ~tiny cost without benefit).

        Returns a status dict (always — never raises). Closed enum:
        - ``"skipped"`` — non-Ollama model. No work needed.
        - ``"warmed"`` — ping completed, model loaded into Ollama RAM.
        - ``"failed"`` — Ollama unreachable, model not pulled, or timeout.
                         User's first turn pays the cost; not catastrophic.

        Bounded by ``timeout`` (default 30s) — pre-warm MUST NEVER block
        boot indefinitely. Bypasses ``_call_with_retry`` so transient
        errors fail fast rather than retry-storm at startup.
        """
        if not self._model.startswith("ollama/"):
            return {"status": "skipped", "model": self._model}
        # Short-circuit: if the provider was already marked unreachable
        # in this boot window, skip the warmup ping. Eliminates the
        # redundant "LLM pre-warm failed" warning that fires 20s after
        # the canonical "Ollama not reachable" message during startup.
        if _is_provider_unreachable(self._model):
            return {
                "status": "skipped",
                "model": self._model,
                "reason": "provider_known_unreachable",
            }
        try:
            import litellm
            messages = [{"role": "user", "content": "ping"}]
            # 1-token cap forces the cheapest possible generation. Ollama
            # still has to LOAD the model (which is the whole point) but
            # we don't burn tokens on a real reply.
            extra = self._ollama_kwargs(
                self._model, messages, max_tokens=1,
                keep_alive=self._keep_alive,
            )
            await asyncio.wait_for(
                litellm.acompletion(
                    model=self._model,
                    messages=messages,
                    max_tokens=1,
                    temperature=0,
                    api_base=self._api_base,
                    **extra,
                ),
                timeout=timeout,
            )
            return {"status": "warmed", "model": self._model}
        except Exception as exc:
            return {
                "status": "failed",
                "model": self._model,
                "error": str(exc)[:200],
            }

    async def keep_warm_ping(self, *, model: str | None = None, timeout: float = 20.0) -> dict:
        """Pin the local Ollama model resident via a direct ``/api/generate`` ping.

        2026-06-15 (cosmic-voice): litellm's ``ollama/`` (completion) path does
        NOT forward ``keep_alive`` for text generation — only for embeddings
        (see litellm ollama/completion/handler.py special_optional_params). So
        the configured ``models.yaml -> ollama.keep_alive`` NEVER reaches Ollama
        and every chat turn resets the model to Ollama's 5-minute default. The
        practical effect: the ~10GB chat model unloads ~5min after the last
        turn, so the FIRST voice turn after any idle break pays a 2-7s cold
        load — the dominant "the response lags" complaint.

        We bypass litellm and POST directly to Ollama's ``/api/generate`` with
        the configured ``keep_alive`` (``-1`` = indefinite by default). Ollama
        DOES honour the param on its native API (verified). Called periodically
        from the lifespan keep-warm loop (interval < 5min) so a chat turn's
        timer-reset never gets a chance to unload the model. ``num_ctx`` is
        the chat floor, or the larger context a chat turn already loaded, so
        the ping never reloads the model into a different resident context.

        ``model`` overrides which model to pin (e.g. the agent's capable-tier
        chat model resolved via ModelRouter — the one the voice path actually
        loads, which differs from this provider's own ``self._model``). When
        ``None``, pins ``self._model``. Accepts a bare name or an ``ollama/``-
        prefixed name.

        No-op for non-Ollama models. Never raises. Returns a status dict:
        ``"skipped"`` | ``"pinned"`` | ``"failed"``.
        """
        target = model or self._model
        if not target.startswith("ollama/"):
            return {"status": "skipped", "model": target}
        if _is_provider_unreachable(target):
            return {"status": "skipped", "reason": "provider_known_unreachable"}
        bare = target.split("/", 1)[-1]
        base = self._effective_api_base(target) or OLLAMA_BASE
        payload: dict = {
            "model": bare,
            "prompt": "ok",
            "stream": False,
            # Pass the configured keep_alive verbatim (-1 indefinite by default;
            # any value larger than the keep-warm interval keeps it resident).
            "keep_alive": self._keep_alive,
            "options": {
                "num_predict": 1,
                "num_ctx": UniversalProvider._OLLAMA_NUM_CTX_FLOOR,
            },
        }
        try:
            import httpx

            if getattr(self, "_ollama_readiness", DEFAULT_READINESS).enabled:
                ready = await ollama_readiness.ensure_loaded(
                    bare, api_base=base, num_ctx=payload["options"]["num_ctx"],
                    keep_alive=self._keep_alive, timeout_s=timeout,
                )
                payload["options"]["num_ctx"] = ready.num_ctx

            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(f"{base}/api/generate", json=payload)
                resp.raise_for_status()
            return {"status": "pinned", "model": bare, "keep_alive": self._keep_alive}
        except Exception as exc:
            return {"status": "failed", "model": bare, "error": str(exc)[:160]}

    async def check_health(self) -> tuple[bool, str]:
        """Quick connectivity check. Returns (healthy, error_or_empty)."""
        try:
            from agntspace.llm.base import Message
            await self.complete(
                messages=[Message(role="user", content="ping")],
                system="Reply with exactly: pong",
                max_tokens=10,
                temperature=0,
            )
            self._healthy = True
            self._last_error = ""
            return True, ""
        except Exception as exc:
            self._healthy = False
            self._last_error = str(exc)[:200]
            return False, self._last_error

    # ── internal retry helper ────────────────────────────────────────

    async def _call_with_retry(
        self,
        method_name: str,
        model: str,
        api_key: str | None,
        api_base: str | None,
        **kwargs,
    ):
        """Call litellm.acompletion with retry + optional failover.

        Returns the raw litellm response object.
        """
        # GPT-5 family rejects any temperature != 1 (OpenAI API constraint).
        # Rather than track per-version compatibility (gpt-5, gpt-5.1,
        # gpt-5.4, gpt-5-codex all behave slightly differently), drop the
        # temperature kwarg entirely for that family and let the provider
        # use its own default. This lets callers keep their ``temperature=``
        # arguments for non-GPT-5 models without every call site having
        # to branch on the model string.
        #
        # ``openai_reasoning_effort`` (rule 5) derives from the models.yaml
        # thinking effort — computed once here so the primary strip and the
        # fallback re-strip inject the same value when the target is an
        # OpenAI gpt-5.4+ model with tools. Defensive getattr: tests that
        # bypass __init__ via __new__ collapse to the "medium" default.
        _oai_effort = _openai_reasoning_effort_value(getattr(self, "_thinking_config", None))
        kwargs = _strip_unsupported_params(model, _apply_skill_effort(model, kwargs), openai_reasoning_effort=_oai_effort)

        # Enforce an HTTP-level timeout on every LiteLLM call. Without
        # this, a stalled OpenAI/Anthropic connection hangs the whole
        # request forever — the outer ``asyncio.wait_for`` we added in
        # WorkflowSupervisor sends CancelledError but LiteLLM's httpx
        # socket doesn't always honor it. Passing ``timeout=`` to
        # ``litellm.acompletion`` maps to ``httpx.Timeout`` at the network
        # layer, which IS interruptible. Callers can override by passing
        # ``timeout=`` explicitly; otherwise we inject the default.
        kwargs.setdefault("timeout", http_timeout_for(model))

        last_err: LLMError | None = None

        # Defensive reads so tests that bypass __init__ via __new__ still
        # work — getattr returns None / "" when the attribute is missing,
        # which collapses to the legacy single-credential path.
        pool = getattr(self, "_credential_pool", None)
        provider_name = getattr(self, "_provider_name", "") or ""
        pool_active = pool is not None and bool(provider_name)

        # Provider-unreachable short-circuit: when the provider was confirmed
        # down within the last RECHECK_UNREACHABLE_AFTER seconds, fail fast
        # at INFO instead of burning 3 retry attempts × backoff with WARNING
        # spam. Recovery: cache entry self-expires; next caller after the
        # window gets one real retry attempt to test reachability.
        if _is_provider_unreachable(model):
            short_err = LLMError(
                "Cannot reach the LLM provider — check your network or provider URL.",
                provider=_provider_key(model),
                model=model,
                retryable=True,
            )
            log.info(
                "LLM %s for %s skipped — provider %s known unreachable",
                method_name, model, _provider_key(model),
            )
            self._healthy = False
            self._last_error = short_err.reason
            raise short_err

        # Try primary model with retries
        for attempt in range(MAX_RETRIES):
            _attempt_started = time.monotonic()
            # Pool-side credential acquisition. Falls through to the
            # caller-supplied api_key on PoolEmpty / AllCredentialsCoolingDown
            # / any other pool error — the pool is additive, never blocking.
            effective_api_key = api_key
            chosen_cred_id: str = ""
            if pool_active:
                try:
                    choice = pool.acquire(provider_name)  # type: ignore[union-attr]
                    pool_key = (choice.credentials or {}).get("api_key")
                    if pool_key:
                        effective_api_key = pool_key
                        chosen_cred_id = choice.cred_id
                except Exception:  # noqa: BLE001
                    # PoolEmpty (no pool registered for this provider) and
                    # AllCredentialsCoolingDown (every key in cooldown) both
                    # land here. Single-credential path picks up the slack.
                    pass

            try:
                result = await litellm.acompletion(
                    model=_litellm_target(model, has_tools=bool(kwargs.get("tools"))),
                    api_key=effective_api_key,
                    api_base=api_base,
                    **kwargs,
                )
                # Tell the pool this credential succeeded — resets the
                # consecutive-429 counter so a transient 429 doesn't
                # permanently shadow a healthy key.
                if pool_active and chosen_cred_id:
                    try:
                        pool.report_success(provider_name, chosen_cred_id)  # type: ignore[union-attr]
                    except Exception:  # noqa: BLE001
                        pass
                # Provider successfully responded — clear any stale
                # unreachable flag so subsequent callers don't pay the
                # short-circuit cost during a healthy window.
                _clear_provider_unreachable(model)
                self._healthy = True
                self._last_error = ""
                return result
            except LLMError:
                raise
            except Exception as exc:
                last_err = _classify_error(exc, model)
                # Pool-side outcome reporting. Distinguish 429s (cooldown
                # the credential to spread load to siblings) from other
                # failures (no cooldown — those aren't quota-related).
                # Pre-existing _classify_error tags 429s with the canonical
                # reason "Rate limited by the provider — try again in a
                # moment." which is the load-bearing detection signal.
                if pool_active and chosen_cred_id:
                    try:
                        if _is_rate_limit_error(last_err, exc):
                            pool.report_rate_limited(  # type: ignore[union-attr]
                                provider_name,
                                chosen_cred_id,
                                retry_after=_extract_retry_after(exc),
                            )
                        else:
                            pool.report_failure(provider_name, chosen_cred_id)  # type: ignore[union-attr]
                    except Exception:  # noqa: BLE001
                        pass
                if not last_err.retryable or attempt == MAX_RETRIES - 1:
                    break
                # Connection-class failures: mark the provider unreachable
                # so concurrent / subsequent callers fail fast at INFO
                # instead of independently re-discovering the same outage.
                # Done on the FIRST failure (attempt == 0) — we want N=1
                # callers to detect, not all of them to burn retries first.
                if attempt == 0 and _is_connection_error(last_err):
                    _mark_provider_unreachable(model, reason=last_err.reason)
                delay = min(RETRY_BASE_DELAY * (2 ** attempt), RETRY_MAX_DELAY)
                log.warning(
                    "LLM %s attempt %d/%d failed (retryable): %s — retrying in %.1fs",
                    method_name, attempt + 1, MAX_RETRIES, last_err.reason, delay,
                )
                # Tell whoever is waiting (a chat turn's TurnRegistry note,
                # via llm/progress.py). A three-minute timeout followed by a
                # silent retry is otherwise indistinguishable, from the
                # user's chair, from a dead agent (2026-09-10).
                notify_llm_progress({
                    "kind": "retry",
                    "method": method_name,
                    "model": model,
                    "attempt": attempt + 2,  # the attempt about to start, 1-based
                    "max_attempts": MAX_RETRIES,
                    "reason": last_err.reason,
                    "waited_s": round(time.monotonic() - _attempt_started, 1),
                    "delay_s": delay,
                })
                await asyncio.sleep(delay)

        # Log LLM failure to activity logger
        if (
            last_err
            and not _SUPPRESS_LLM_FAILURE_EVENT.get()
            and hasattr(self, "_activity")
            and self._activity
        ):
            try:
                self._activity.log("llm", "error", f"{model} failed: {last_err.reason}",
                                   {"model": model, "error": last_err.reason,
                                    "retryable": last_err.retryable, "method": method_name},
                                   importance="high")
            except Exception:
                pass

        # Try fallback model if available
        if last_err and self._fallback_model and model != self._fallback_model:
            log.warning(
                "Primary model %s failed, falling back to %s: %s",
                model, self._fallback_model, last_err.reason,
            )
            notify_llm_progress({
                "kind": "fallback",
                "method": method_name,
                "model": model,
                "fallback": self._fallback_model,
                "reason": last_err.reason,
            })
            if hasattr(self, "_activity") and self._activity:
                try:
                    self._activity.log("llm", "fallback", f"Switching to {self._fallback_model}",
                                       {"primary": model, "fallback": self._fallback_model},
                                       importance="high")
                except Exception:
                    pass
            try:
                # Re-strip per the ACTUAL fallback target — rule 5 runs
                # symmetrically here: an OpenAI-primary's reasoning_effort
                # is removed for an Anthropic fallback (budget_tokens
                # hazard), and an Anthropic-primary's tool call gains it
                # when failing over to an OpenAI gpt-5.4+ target.
                fb_kwargs = _strip_unsupported_params(
                    self._fallback_model, _apply_skill_effort(self._fallback_model, kwargs, fallback_of=model),
                    openai_reasoning_effort=_oai_effort,
                )
                result = await litellm.acompletion(
                    model=_litellm_target(self._fallback_model, has_tools=bool(kwargs.get("tools"))),
                    api_key=self._fallback_api_key or api_key,
                    api_base=api_base if self._fallback_model.startswith("ollama/") else None,
                    **fb_kwargs,
                )
                self._healthy = True
                self._last_error = ""
                return result
            except LLMError:
                raise
            except Exception as exc:
                fallback_err = _classify_error(exc, self._fallback_model)
                log.error("Fallback model %s also failed: %s", self._fallback_model, fallback_err.reason)
                # Raise the original error — it's more informative
                raise last_err from exc

        if last_err:
            self._healthy = False
            self._last_error = last_err.reason
            log.info("LLM %s failed: %s", method_name, last_err.reason)
            raise last_err

    # ── public API ───────────────────────────────────────────────────

    async def complete(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        response_schema: dict | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        # ``fallback_models`` is consumed by the RoutingProvider facade before
        # delegating here; accepted + ignored so a direct (non-facade) call with
        # the kwarg doesn't crash. The leaf keeps its own single ``fallback_model``.
        effective_model = model or self._model
        max_tokens = _floor_gemini_max_tokens(effective_model, max_tokens)
        msgs = self._build_messages(messages, system, model=effective_model)

        # Ollama-specific kwargs (num_ctx + keep_alive) — empty for non-Ollama.
        # See _ollama_kwargs docstring for the perf rationale.
        # An image call unloads other resident models first and does not pin
        # the vision model: on a 16GB GPU the chat model otherwise leaves no
        # room, and the call fails before the photo is read.
        keep_alive = self._keep_alive
        if (
            str(effective_model).startswith("ollama/")
            and _message_has_image(messages)
        ):
            keep_alive = self._OLLAMA_VISION_KEEP_ALIVE
            try:
                await asyncio.to_thread(release_other_ollama_models, effective_model)
            except Exception:
                log.debug(
                    "could not free Ollama memory before a vision call",
                    exc_info=True,
                )
        extra_kwargs = await self._ollama_call_kwargs(
            effective_model, msgs, max_tokens,
            keep_alive=keep_alive,
        )
        # Adaptive thinking (P1) — empty for non-adaptive-capable models.
        # _strip_unsupported_params drops the sampling params this implies.
        extra_kwargs.update(self._thinking_kwargs(effective_model))
        # Structured outputs (P2) — composes with P1's effort in ONE
        # output_config dict (setdefault merge; _thinking_kwargs returns a
        # fresh dict per call so the mutation is safe). None when the model
        # can't enforce — caller's defensive parser handles that path.
        _fmt = self._structured_output_format(effective_model, response_schema)
        if _fmt is not None:
            extra_kwargs.setdefault("output_config", {})["format"] = _fmt

        resp = await self._call_with_retry(
            "complete",
            model=effective_model,
            api_key=self._api_key,
            api_base=self._effective_api_base(effective_model),
            messages=msgs,
            max_tokens=max_tokens,
            temperature=temperature,
            **extra_kwargs,
        )

        choice = resp.choices[0]
        cache_read, cache_write = _extract_cache_tokens(resp)
        return LLMResponse(
            content=choice.message.content or "",
            model=resp.model or self._model,
            input_tokens=resp.usage.prompt_tokens if resp.usage else 0,
            output_tokens=resp.usage.completion_tokens if resp.usage else 0,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
            provider_cost=_extract_provider_cost(resp),
            stop_reason=choice.finish_reason,
        )

    async def complete_vision(
        self,
        prompt: str,
        images: list,
        system: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.3,
        model: str | None = None,
    ) -> LLMResponse:
        """Analyze images with a text prompt, auto-routing to a vision-capable
        model when the active chat model is text-only.

        Architectural commitment (2026-05-29): vision calls succeed if a
        vision-capable model is installed, regardless of which model is active
        for chat. The factory resolves ``self._vision_model`` to an installed
        vision-capable Ollama model when the active local model can't see
        images. When ``self._vision_model`` is None (cloud default models are
        vision-capable / active local model already handles vision / no vision
        model installed) the call uses the active model — and if that model is
        blind, the caller's structured-failure path reports it honestly.

        ``model`` (optional) is an explicit per-call override that WINS over the
        auto-route — used to send a receipt to a stronger model the caller
        chose. An explicit override also bypasses the blind-model raise (the
        caller asserted a model); a bogus name surfaces as the normal LLM error.

        Overrides the base.py generic impl, which always used the active model.
        """
        explicit = (model or "").strip()
        vision_model = getattr(self, "_vision_model", None)
        # No vision model available + active model is text-only → raise a
        # clear, actionable error instead of sending the image to a blind
        # model that fabricates a refusal. The caller (e.g. finance ingest)
        # surfaces this as a specific "install a vision model" message.
        # Skipped when the caller passed an explicit model override.
        if not explicit and not vision_model:
            reason = getattr(self, "_vision_unavailable_reason", "") or ""
            if reason:
                raise VisionUnavailableError(reason, model=self._model, retryable=False)

        content: list[dict] = [{"type": "text", "text": prompt}]
        for img in images:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{img.media_type};base64,{img.base64_data}"},
            })
        messages = [Message(role="user", content=content)]

        # Explicit override wins; else route to the resolved vision model only
        # when it differs from the active model — passing model=None lets
        # complete() use self._model (preserves cloud + already-vision-capable-
        # local behavior exactly).
        if explicit:
            route_model = explicit
        else:
            route_model = vision_model if (vision_model and vision_model != self._model) else None
        if route_model:
            log.info("Routing vision call to %s (active model %s)", route_model, self._model)
        return await self.complete(
            messages=messages,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            model=route_model,
        )

    async def complete_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        # ``fallback_models`` consumed by the RoutingProvider facade; accepted +
        # ignored here (leaf keeps its own single ``fallback_model``).
        import json

        effective_model = model or self._model
        max_tokens = _floor_gemini_max_tokens(effective_model, max_tokens)
        msgs = self._build_messages(messages, system, model=effective_model)

        # Convert tool format to OpenAI function calling format
        # (LiteLLM uses OpenAI format universally)
        oai_tools = []
        for t in tools:
            oai_tools.append({
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("input_schema", {}),
                },
            })

        # Ollama-specific kwargs (num_ctx + keep_alive) — empty for non-Ollama.
        extra_kwargs = await self._ollama_call_kwargs(
            effective_model, msgs, max_tokens,
            keep_alive=self._keep_alive,
            tools=oai_tools,
        )
        # Adaptive thinking (P1) — empty for non-adaptive-capable models.
        extra_kwargs.update(self._thinking_kwargs(effective_model))

        resp = await self._call_with_retry(
            "complete_with_tools",
            model=effective_model,
            api_key=self._api_key,
            api_base=self._effective_api_base(effective_model),
            messages=msgs,
            max_tokens=max_tokens,
            temperature=temperature,
            tools=oai_tools if oai_tools else None,
            **extra_kwargs,
        )

        choice = resp.choices[0]
        text = choice.message.content or ""
        tool_calls = []
        _args_cut = False

        if choice.message.tool_calls:
            for tc in choice.message.tool_calls:
                args = tc.function.arguments
                try:
                    parsed = json.loads(args) if isinstance(args, str) else args
                except (ValueError, TypeError) as _parse_exc:
                    log.warning(
                        "complete_with_tools: unparseable arguments for %s (%d chars)",
                        tc.function.name, len(args or ""),
                    )
                    parsed = unparseable_arguments(args or "", str(_parse_exc))
                    _args_cut = True
                tool_calls.append(ToolCall(id=tc.id, name=tc.function.name, input=parsed))

        cache_read, cache_write = _extract_cache_tokens(resp)
        return LLMResponse(
            content=text,
            model=resp.model or self._model,
            input_tokens=resp.usage.prompt_tokens if resp.usage else 0,
            output_tokens=resp.usage.completion_tokens if resp.usage else 0,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
            provider_cost=_extract_provider_cost(resp),
            stop_reason="length" if _args_cut else choice.finish_reason,
            tool_calls=tool_calls,
            raw_content=choice.message,
        )

    async def stream_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """Native streaming tool-call round. See base.LLMProvider.stream_with_tools.

        ``fallback_models`` is accepted for call-site uniformity and ignored,
        for the same reason ``stream`` ignores it: yielded chunks cannot be
        retracted, so a mid-stream model swap would corrupt the turn.
        """
        import json


        effective_model = model or self._model
        max_tokens = _floor_gemini_max_tokens(effective_model, max_tokens)
        msgs = self._build_messages(messages, system, model=effective_model)

        oai_tools = [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("input_schema", {}),
                },
            }
            for t in tools
        ]

        extra_kwargs = await self._ollama_call_kwargs(
            effective_model, msgs, max_tokens, keep_alive=self._keep_alive,
            tools=oai_tools, stream=True,
        )
        extra_kwargs.update(self._thinking_kwargs(effective_model))

        resp = await self._call_with_retry(
            "stream_with_tools",
            model=effective_model,
            api_key=self._api_key,
            api_base=self._effective_api_base(effective_model),
            messages=msgs,
            max_tokens=max_tokens,
            temperature=temperature,
            tools=oai_tools if oai_tools else None,
            stream=True,
            stream_options={"include_usage": True},
            **extra_kwargs,
        )

        full_content = ""
        stop_reason: str | None = None
        final_chunk = None
        # Tool calls arrive in FRAGMENTS across chunks: the first carries id +
        # name, later ones append slices of the JSON argument string, and they
        # are correlated by `index`, not by id (which is absent after the
        # first). Accumulating by index is the whole difference between a
        # working tool call and a truncated one.
        acc: dict[int, dict] = {}

        async for chunk in resp:
            if chunk.choices:
                choice = chunk.choices[0]
                delta = choice.delta
                if getattr(delta, "content", None):
                    full_content += delta.content
                    yield StreamChunk(delta=delta.content)
                for tc in getattr(delta, "tool_calls", None) or []:
                    idx = getattr(tc, "index", 0) or 0
                    # Ollama emits whole native calls with distinct IDs but
                    # LiteLLM assigns index=0 again in each chunk. Joining by
                    # that index corrupts two calls into concatenated JSON.
                    if effective_model.startswith("ollama/") and getattr(tc, "id", None):
                        idx = next((key for key, value in acc.items() if value["id"] == tc.id), len(acc))
                    slot = acc.setdefault(idx, {"id": "", "name": "", "args": ""})
                    if getattr(tc, "id", None):
                        slot["id"] = tc.id
                    fn = getattr(tc, "function", None)
                    if fn is not None:
                        if getattr(fn, "name", None):
                            slot["name"] = fn.name
                        if getattr(fn, "arguments", None):
                            slot["args"] += fn.arguments
                if choice.finish_reason and stop_reason is None:
                    stop_reason = choice.finish_reason
            if getattr(chunk, "usage", None):
                final_chunk = chunk

        tool_calls: list[ToolCall] = []
        # The assistant turn as the API must see it NEXT round. Non-streaming
        # calls hand back the provider's own message object; fragments give us
        # nothing to hand back, so we rebuild it. Without this the agent
        # appends an assistant message with no tool_calls, and the tool RESULT
        # that follows references a call id nothing declares — OpenAI answers
        # "No tool call found for function call output with call_id …" and the
        # whole second round 400s. Arguments go back as the model's own raw
        # string, never re-serialized, so nothing is normalized under it.
        raw_tool_calls: list[dict] = []
        _args_cut = False
        for idx in sorted(acc):
            slot = acc[idx]
            if not slot["name"]:
                continue
            raw = slot["args"] or "{}"
            raw_tool_calls.append({
                "id": slot["id"],
                "type": "function",
                "function": {"name": slot["name"], "arguments": raw},
            })
            try:
                parsed = json.loads(raw)
            except (ValueError, TypeError) as _parse_exc:
                # A truncated or malformed argument string must not take the
                # whole turn down: the agent validates tool names and inputs,
                # and an empty input surfaces as a tool error the user can see
                # — silently dropping the call would look like the model
                # ignored the request.
                log.warning(
                    "stream_with_tools: unparseable arguments for %s (%d chars)",
                    slot["name"], len(raw),
                )
                # NOT `{}` (2026-09-18): an empty input made the TOOL explain
                # the failure from its own validation ("title is required."
                # about a call whose title came first), and the agent relayed
                # that false reason. The marker makes every execution path
                # refuse with the true one — see `arguments_error_result`.
                parsed = unparseable_arguments(raw, str(_parse_exc))
                _args_cut = True
            tool_calls.append(ToolCall(id=slot["id"], name=slot["name"], input=parsed))

        if _args_cut:
            # litellm's Responses-API bridge reports `stop` for a stream that
            # ended at the output ceiling (measured on gpt-5.6-terra: 2,417
            # chars of a 5,285-char call, finish_reason "stop"). A cut-off
            # tool call IS a length stop; say so.
            stop_reason = "length"

        usage = getattr(final_chunk, "usage", None) if final_chunk else None
        input_tokens = getattr(usage, "prompt_tokens", 0) or 0 if usage else 0
        output_tokens = getattr(usage, "completion_tokens", 0) or 0 if usage else 0
        cache_read, cache_write = _extract_cache_tokens(final_chunk) if final_chunk else (0, 0)

        yield StreamChunk(
            delta="",
            done=True,
            response=LLMResponse(
                content=full_content,
                model=(getattr(final_chunk, "model", None) or effective_model),
                stop_reason=stop_reason or "stop",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cache_read_tokens=cache_read,
                cache_write_tokens=cache_write,
                provider_cost=_extract_provider_cost(final_chunk) if final_chunk else None,
                tool_calls=tool_calls,
                raw_content=(
                    {
                        "role": "assistant",
                        "content": full_content or None,
                        "tool_calls": raw_tool_calls,
                    }
                    if raw_tool_calls
                    else None
                ),
            ),
        )

    async def stream(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        # ``fallback_models`` accepted for call-site uniformity, ignored on the
        # streaming path (can't retract yielded chunks). See base.LLMProvider.stream.
        effective_model = model or self._model
        max_tokens = _floor_gemini_max_tokens(effective_model, max_tokens)
        msgs = self._build_messages(messages, system, model=effective_model)

        # Ollama-specific kwargs (num_ctx + keep_alive) — empty for non-Ollama.
        # Pre-Sprint-α `stream()` skipped these entirely, silently truncating
        # long Ollama prompts AND missing the keep_alive perf win.
        extra_kwargs = await self._ollama_call_kwargs(
            effective_model, msgs, max_tokens,
            keep_alive=self._keep_alive, stream=True,
        )
        # Adaptive thinking (P1). Thinking deltas stream as litellm
        # ``reasoning_content`` (not ``delta.content``) so the chunk parser
        # below is unaffected — the user sees a pause, then the answer.
        extra_kwargs.update(self._thinking_kwargs(effective_model))

        resp = await self._call_with_retry(
            "stream",
            model=effective_model,
            api_key=self._api_key,
            api_base=self._effective_api_base(effective_model),
            messages=msgs,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True,
            # Opt in to the trailing usage chunk. OpenAI/LiteLLM omit usage from
            # streaming responses unless this is set; without it every chat_stream
            # row is recorded with 0 tokens and $0.
            stream_options={"include_usage": True},
            **extra_kwargs,
        )

        full_content = ""
        stop_reason: str | None = None
        final_chunk = None
        async for chunk in resp:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta.content:
                    full_content += delta.content
                    yield StreamChunk(delta=delta.content)
                if chunk.choices[0].finish_reason and stop_reason is None:
                    stop_reason = chunk.choices[0].finish_reason
            # Usage typically arrives in a trailing chunk with empty choices.
            # Keep the most recent chunk that carries a populated usage block.
            if getattr(chunk, "usage", None):
                final_chunk = chunk

        usage = getattr(final_chunk, "usage", None) if final_chunk else None
        input_tokens = getattr(usage, "prompt_tokens", 0) or 0 if usage else 0
        output_tokens = getattr(usage, "completion_tokens", 0) or 0 if usage else 0
        cache_read, cache_write = _extract_cache_tokens(final_chunk) if final_chunk else (0, 0)
        provider_cost = _extract_provider_cost(final_chunk) if final_chunk else None

        yield StreamChunk(
            delta="",
            done=True,
            response=LLMResponse(
                content=full_content,
                # The model that ANSWERED (2026-09-18): `self._model` is the
                # provider's default, which a per-call `model=` does not change —
                # a pinned chat was labelled with whichever model built the provider.
                model=effective_model,
                stop_reason=stop_reason or "stop",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cache_read_tokens=cache_read,
                cache_write_tokens=cache_write,
                provider_cost=provider_cost,
            ),
        )

    def _build_messages(self, messages: list[Message], system: str | None, model: str | None = None) -> list[dict]:
        msgs: list[dict] = []
        if system:
            # Anthropic prompt caching: mark the system prompt for caching.
            # The system prompt (identity, skills, memory) is largely static
            # across calls, so caching gives ~90% discount on cached input tokens.
            # OpenAI caches automatically for prompts >1024 tokens — no markers needed.
            #
            # B1: split on the stable/volatile boundary so cache_control wraps
            # only the STABLE prefix. partition() handles every case: with a
            # boundary → (stable, sep, volatile); without → (whole, "", "").
            effective = model or self._model
            stable_part, _sep, volatile_part = system.partition(SYSTEM_CACHE_BOUNDARY)
            if effective.startswith("anthropic/") or "claude" in effective.lower():
                content: list[dict] = [{
                    "type": "text",
                    "text": stable_part,
                    "cache_control": {"type": "ephemeral"},
                }]
                if volatile_part:
                    # Per-turn suffix in a SEPARATE, uncached block so it never
                    # invalidates the cached prefix above.
                    content.append({"type": "text", "text": volatile_part})
                msgs.append({"role": "system", "content": content})
            else:
                # OpenAI / local: plain string; strip the boundary marker so the
                # rendered content is byte-identical to the composed prompt.
                msgs.append({"role": "system", "content": stable_part + volatile_part})
        for m in messages:
            if m.role == "tool" and m.tool_call_id:
                # Tool result: OpenAI format
                msgs.append({
                    "role": "tool",
                    "tool_call_id": m.tool_call_id,
                    "content": m.content if isinstance(m.content, str) else str(m.content),
                })
            elif m.role == "assistant" and isinstance(m.content, dict):
                # Already an OpenAI-shaped assistant message. The streaming
                # tool path builds this by hand (there is no provider message
                # object to borrow when the reply arrived as fragments), and
                # it MUST pass through intact: str()-ing it would drop the
                # tool_calls, and the next round's tool result would then
                # reference a call id nothing declares — "No tool call found
                # for function call output with call_id …".
                msgs.append(m.content)
            elif m.role == "assistant" and not isinstance(m.content, str):
                # Raw LLM message object (has tool_calls) — pass as dict
                try:
                    msgs.append(m.content.model_dump())
                except (AttributeError, TypeError):
                    msgs.append({"role": "assistant", "content": str(m.content)})
            else:
                msgs.append({"role": m.role, "content": m.content})
        return msgs
