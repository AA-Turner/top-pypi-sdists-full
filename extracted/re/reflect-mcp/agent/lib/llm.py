# @scry.entry
# id: code.llm-routing-helper~56e815ee
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:credentials"
#   - "credentials"
#   - "topic:auth"
#   - "auth"
#   - "topic:llm-routing"
#   - "llm-routing"
#   - "scope:lib"
#   - "lib"
# summary: >
#   LLM routing helper for reflect-mcp. Routes calls to anthropic.Anthropic()
#   (proxy/api schemes) or claude_agent_sdk.query() (cli/aws_bedrock schemes)
#   based on REFLECT_CREDENTIAL_SCHEME. A provider-qualified model slug
#   ("qwen/...") routes to the providers.yaml provider entry's
#   Anthropic-compatible endpoint (OpenRouter): key from the secrets
#   store, every call spend-guard checked and settled with its cost at
#   the model's OpenRouter prices (Completion.cost_usd; directive
#   306ab606). The reply text is every text block joined (_reply_text):
#   a thinking model (Qwen through OpenRouter) can put a ThinkingBlock
#   first, so content[0].text is not safe. Provides complete() (sync),
#   acomplete() (async) and complete_with_usage() with
#   bootstrap_reflect_credentials() built-in.
#   Also: llm.py, llm routing, scheme detection, complete, acomplete,
#   cli scheme, aws_bedrock scheme, anthropic client, sdk call,
#   OpenRouter route, provider slug, qwen routing, cost_usd,
#   model_cost_usd, spend cap per call, _openrouter_call_usage,
#   ThinkingBlock, thinking block first, _reply_text, text blocks,
#   persist_session, no-session-persistence, reply not written to disk.
# rationale: >
#   Before this module, gate.py, sanitize.py, and status_synthesizer.py each
#   called anthropic.Anthropic() directly, which only works under proxy/api
#   schemes. The cli and aws_bedrock schemes require the SDK subprocess path.
#   This module centralises the routing so adding a new scheme in future
#   only touches one file.
# applies: >
#   adding a new credential scheme, debugging LLM calls under cli/aws_bedrock,
#   migrating a call site from anthropic.Anthropic() to scheme-aware routing,
#   routing a qwen or other provider-qualified model through OpenRouter,
#   reading what one llm call cost
# seeded_questions:
#   - "How does reflect route LLM calls under the cli scheme?"
#   - "How does a qwen/... model reach OpenRouter in llm.py?"
#   - "Where is the OpenRouter spend cap checked for a background call?"
#   - "Completion.cost_usd model_cost_usd prices"
#   - "Why did a Qwen call raise ThinkingBlock has no attribute text?"
#   - "agent/lib/llm.py complete acomplete"
#   - "REFLECT_CREDENTIAL_SCHEME routing helper"
#   - "gate sanitize status_synthesizer cli aws_bedrock fix"
# @scry.entry.end
"""LLM routing helper — calls the right client based on
REFLECT_CREDENTIAL_SCHEME.

  proxy / api / REFLECT_USE_API=1  → anthropic.Anthropic().messages.create()
  cli / aws_bedrock                → claude_agent_sdk.query()

Callers import this module instead of calling anthropic.Anthropic() directly
so that the ``cli`` and ``aws_bedrock`` schemes work in gate.py, sanitize.py,
and the dashboard status synthesizer.

Usage (sync callers — gate.py, sanitize.py)::

    from agent.lib.llm import complete
    text = complete(prompt, model="claude-haiku-4-5", max_tokens=200,
                    timeout_s=30.0, system=sys_prompt)

Usage (async callers — status_synthesizer.py)::

    from agent.lib import llm
    text = await llm.acomplete(prompt, model=..., max_tokens=...,
                               timeout_s=..., system=...)

Both functions call ``bootstrap_reflect_credentials()`` internally and are
safe to call multiple times (idempotent bootstrap).

``complete()`` raises ``RuntimeError`` if called from a coroutine with a
running event loop — use ``acomplete()`` from async contexts.

A caller that counts its own cost (gate.py) calls
``complete_with_usage()``, which returns the text together with the
token counts the call path reported.  ``complete()`` and ``acomplete()``
return the text only.
"""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import os
import tempfile
from dataclasses import dataclass
from typing import Optional


@dataclass
class Completion:
    """A reply and the token counts the call path reported for it.

    The four counts are 0 when the path reported none.  The prompt is
    split the way the API bills it: ``input_tokens`` at the input price,
    ``cache_write_tokens`` and ``cache_read_tokens`` at the cache prices.
    """
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    stop_reason: str = ""  # "max_tokens" when a capped SDK reply was cut
    cost_usd: float = 0.0  # what the call cost; 0.0 when the path reports none

    @property
    def prompt_tokens(self) -> int:
        """Every token sent: uncached, written to cache and read from it."""
        return (self.input_tokens + self.cache_write_tokens
                + self.cache_read_tokens)

    @property
    def usage_reported(self) -> bool:
        """True when the call path reported how many tokens were sent."""
        return self.prompt_tokens > 0


def _usage_count(usage, name: str) -> int:
    """One count from a usage block (a dict or an object); 0 if absent."""
    if usage is None:
        return 0
    value = usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, value)


def _reply_text(resp) -> str:
    """The reply's text: every text block joined. A thinking model
    (Qwen through OpenRouter, a Claude 5.x model) can put a thinking
    block first, so content[0] is not always the text (seen live
    2026-12-28: 'ThinkingBlock' object has no attribute 'text')."""
    return "".join(b.text for b in resp.content
                   if getattr(b, "type", "text") == "text")


def _completion(text: str, usage) -> Completion:
    return Completion(
        text=text,
        input_tokens=_usage_count(usage, "input_tokens"),
        output_tokens=_usage_count(usage, "output_tokens"),
        cache_write_tokens=_usage_count(usage, "cache_creation_input_tokens"),
        cache_read_tokens=_usage_count(usage, "cache_read_input_tokens"),
    )


# ---- the OpenRouter route (provider-qualified model slugs) --------------
# A model slug with a vendor prefix ("qwen/...") goes to the provider
# entry in providers.yaml (agent/lib/provider.resolve_model_provider),
# whose Anthropic-compatible endpoint takes the same Messages call. The
# key comes from the secrets store, never the environment, and every
# call passes the provider's spend cap (directive 306ab606).

def _is_provider_slug(model: str) -> bool:
    return "/" in model


_PRICES: Optional[dict] = None  # model slug -> per-token prices, fetched once


def _model_prices(model: str) -> Optional[dict]:
    """The model's per-token USD prices from OpenRouter's public models
    list, fetched once per process. None when the list cannot be read or
    does not name the model; a caller then settles with its estimate."""
    global _PRICES
    if _PRICES is None:
        _PRICES = {}
        try:
            import json
            import urllib.request
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/models",
                headers={"User-Agent": "reflect-llm"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for m in data.get("data") or []:
                p = m.get("pricing") or {}
                try:
                    _PRICES[m["id"]] = {
                        "prompt": float(p.get("prompt") or 0),
                        "completion": float(p.get("completion") or 0),
                        "cache_read": float(p.get("input_cache_read")
                                            or p.get("prompt") or 0),
                        "cache_write": float(p.get("input_cache_write")
                                             or p.get("prompt") or 0),
                    }
                except (TypeError, ValueError, KeyError):
                    continue
        except Exception:  # noqa: BLE001 - prices are best-effort
            pass
    return _PRICES.get(model)


_SPEND_ROLE: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "llm_spend_role", default=None)


@contextlib.contextmanager
def spending_as(role: str):
    """Charge the provider calls made inside the block to *role*'s own
    spend bucket and daily cap (agent/lib/spend_guard.py)."""
    token = _SPEND_ROLE.set(role)
    try:
        yield
    finally:
        _SPEND_ROLE.reset(token)


def model_cost_usd(model: str, input_tokens: int, output_tokens: int,
                   cache_write_tokens: int = 0, cache_read_tokens: int = 0) -> float:
    """What a call cost at the model's OpenRouter prices; 0.0 when the
    prices are unknown. For a caller that keeps its own cost ledger."""
    p = _model_prices(model)
    if not p:
        return 0.0
    return (input_tokens * p["prompt"] + output_tokens * p["completion"]
            + cache_write_tokens * p["cache_write"]
            + cache_read_tokens * p["cache_read"])


def _openrouter_call_usage(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    max_retries: Optional[int] = None,
) -> Completion:
    """One Messages call to the provider entry's Anthropic-compatible
    endpoint, spend-guard checked before and settled after."""
    from agent.lib import provider, spend_guard
    cfg = provider.resolve_model_provider(model)
    prices = _model_prices(model)
    if prices:
        estimate = ((len(prompt) + len(system or "")) // 4 * prices["prompt"]
                    + max_tokens * prices["completion"])
        estimate = max(estimate, 0.0005)
    else:
        estimate = 0.05  # prices unknown: a conservative per-call bound
    role = _SPEND_ROLE.get()
    if not role and not os.environ.get("REFLECT_WAKE_ID", "").strip():
        role = "llm"   # an unnamed background call never joins manual-<day>
    grant = spend_guard.authorize(
        cfg["spend_provider"], estimate, role=role,
        what=f"{role + ' ' if role else ''}llm call {model} via "
             f"{cfg['provider']}")
    import anthropic
    client = anthropic.Anthropic(
        base_url=cfg["base_url"], auth_token=cfg["api_key"],
        **({} if max_retries is None
           else {"max_retries": max(0, int(max_retries))}))
    kwargs: dict = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
        "timeout": timeout_s,
    }
    if system is not None:
        kwargs["system"] = system
    try:
        resp = client.messages.create(**kwargs)
    except BaseException:
        spend_guard.settle(grant.call_id, 0.0)
        raise
    got = _completion(_reply_text(resp), getattr(resp, "usage", None))
    got.cost_usd = model_cost_usd(
        model, got.input_tokens, got.output_tokens,
        got.cache_write_tokens, got.cache_read_tokens)
    spend_guard.settle(grant.call_id, got.cost_usd or estimate)
    return got


def _refuse_running_loop(name: str) -> None:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None:
        way_out = ("use await llm.acomplete() instead" if name == "complete"
                   else "call it from a thread instead")
        raise RuntimeError(
            f"llm.{name}() called with a running event loop; {way_out}"
        )


def complete_with_usage(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    max_retries: Optional[int] = None,
    persist_session: bool = True,
) -> Completion:
    """``complete()`` for a caller that counts what the call cost.

    ``persist_session=False`` is for a caller whose reply must not reach
    disk: under the SDK path the CLI then saves no session transcript
    (the REST paths never write one).

    Same routing, same errors and same time bounds as ``complete()``.
    It returns a ``Completion``: the reply text and the token counts the
    call path reported (the REST response's ``usage``; under the cli and
    aws_bedrock schemes the SDK's ``usage`` block).  A caller that keeps
    a budget uses this one, because ``complete()`` returns the text only
    and a cost worked out from it is a guess.
    """
    _refuse_running_loop("complete_with_usage")
    if _is_provider_slug(model):
        return _call_with_hard_timeout(
            _openrouter_call_usage,
            hard_timeout_s=_hard_timeout(timeout_s, max_retries),
            prompt=prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, max_retries=max_retries,
        )
    from agent.lib.credentials import bootstrap_reflect_credentials
    bootstrap_reflect_credentials()
    scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")
    via_proxy_sdk = _proxy_needs_sdk(model, scheme)
    if scheme not in ("cli", "aws_bedrock") and not via_proxy_sdk:
        return _call_with_hard_timeout(
            _client_call_usage,
            hard_timeout_s=_hard_timeout(timeout_s, max_retries),
            prompt=prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, max_retries=max_retries,
        )
    return asyncio.run(
        _sdk_call_usage(prompt, model=model, max_tokens=max_tokens,
                        timeout_s=timeout_s, system=system,
                        isolated=via_proxy_sdk,
                        persist_session=persist_session)
    )


def complete(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    max_retries: Optional[int] = None,
) -> str:
    """Synchronous LLM call, routed by REFLECT_CREDENTIAL_SCHEME.

    Raises ``RuntimeError`` if an event loop is already running in the
    calling thread; use ``acomplete()`` from async callers.

    ``max_retries`` is how many times the REST client tries again after
    a 429, a 5xx or a timeout.  None keeps the client's own default (2).
    Pass 0 to fail fast: one attempt, and a 429 raises at once instead
    of sleeping for the server's Retry-After.  It has no effect under
    the cli and aws_bedrock schemes, which make one attempt.
    """
    _refuse_running_loop("complete")
    if _is_provider_slug(model):
        return _call_with_hard_timeout(
            _openrouter_call_usage,
            hard_timeout_s=_hard_timeout(timeout_s, max_retries),
            prompt=prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, max_retries=max_retries,
        ).text
    from agent.lib.credentials import bootstrap_reflect_credentials
    bootstrap_reflect_credentials()
    scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")
    if scheme not in ("cli", "aws_bedrock") and not _proxy_needs_sdk(model, scheme):
        # REST path: no event loop. asyncio.run(to_thread(...)) waited on
        # a stuck client thread with no bound (the per-request httpx
        # timeout does not cover every way the thread can block), and on
        # exit asyncio.run joins the executor for up to 300 s more. A
        # dispatch run hung 58 min here on 2026-12-17.
        return _call_with_hard_timeout(
            _client_call,
            hard_timeout_s=_hard_timeout(timeout_s, max_retries),
            prompt=prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, max_retries=max_retries,
        )
    return asyncio.run(
        acomplete(prompt, model=model, max_tokens=max_tokens,
                  timeout_s=timeout_s, system=system,
                  max_retries=max_retries)
    )


def _hard_timeout(timeout_s: float, max_retries: Optional[int] = None) -> float:
    """Wall-clock bound for one REST call including the SDK's retries.

    The anthropic client applies ``timeout_s`` per attempt and retries
    twice by default, with short backoff between attempts.  With an
    explicit ``max_retries`` the bound is one ``timeout_s`` and 5 s of
    margin per attempt: 0 retries gives ``timeout_s + 5``.
    """
    if max_retries is None:
        return timeout_s * 3 + 15
    attempts = max(0, int(max_retries)) + 1
    return (timeout_s + 5) * attempts


def _call_with_hard_timeout(fn, *, hard_timeout_s: float, **kwargs):
    """Run ``fn(**kwargs)`` in a daemon thread; give up after the bound.

    On timeout raises ``TimeoutError`` and abandons the thread. It is a
    daemon thread, so it never keeps the process alive at exit.
    """
    import threading

    box: dict = {}
    ctx = contextvars.copy_context()   # spending_as reaches the thread

    def _run() -> None:
        try:
            box["value"] = ctx.run(fn, **kwargs)
        except BaseException as exc:  # noqa: BLE001
            box["error"] = exc

    t = threading.Thread(target=_run, daemon=True, name="llm-complete")
    t.start()
    t.join(hard_timeout_s)
    if t.is_alive():
        raise TimeoutError(
            f"LLM call did not return within {hard_timeout_s:.0f}s"
        )
    if "error" in box:
        raise box["error"]
    return box["value"]


# The box's Claude Max login (the OAuth proxy) answers a raw Messages call for
# any model but Haiku 4.x with a 429 whose message is just "Error".  The Claude
# Agent SDK is a client the login serves, so those models go through it.
_PROXY_RAW_MODELS = ("claude-haiku-4",)
_LOCAL_PROXY_URLS = ("http://localhost:9000", "http://127.0.0.1:9000")


def _proxy_needs_sdk(model: str, scheme: str) -> bool:
    """True when this call would go raw to the local proxy and be refused.
    REFLECT_LLM_RAW_ONLY=1 keeps every call raw (the test suite sets it, so
    its httpx guard sees every model call)."""
    return (scheme in ("", "proxy")
            and not os.environ.get("REFLECT_USE_API")
            and not os.environ.get("REFLECT_LLM_RAW_ONLY")
            and os.environ.get("ANTHROPIC_BASE_URL", "").rstrip("/") in _LOCAL_PROXY_URLS
            and model.startswith("claude-")
            and not model.startswith(_PROXY_RAW_MODELS))


async def acomplete(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    max_retries: Optional[int] = None,
) -> str:
    """Async LLM call, routed by REFLECT_CREDENTIAL_SCHEME.

    Idempotent: safe to call multiple times in the same process.
    ``max_retries``: see ``complete()``.
    """
    if _is_provider_slug(model):
        got = await asyncio.to_thread(
            _openrouter_call_usage,
            prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, max_retries=max_retries,
        )
        return got.text
    from agent.lib.credentials import bootstrap_reflect_credentials
    bootstrap_reflect_credentials()

    scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")
    use_sdk = scheme in ("cli", "aws_bedrock")

    if _proxy_needs_sdk(model, scheme):
        got = await _sdk_call_usage(
            prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, isolated=True,
        )
        return got.text
    if use_sdk:
        return await _sdk_call(
            prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system,
        )
    else:
        # The REST client is synchronous. Run it in a thread so callers'
        # asyncio.wait_for / asyncio.timeout can actually fire; called
        # inline it blocked the event loop and a hung socket hung the
        # whole progress-summarizer pass (2026-12-15).
        return await asyncio.to_thread(
            _client_call,
            prompt, model=model, max_tokens=max_tokens,
            timeout_s=timeout_s, system=system, max_retries=max_retries,
        )


def _client_call(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    max_retries: Optional[int] = None,
) -> str:
    """Direct Anthropic REST client call (proxy / api schemes)."""
    return _client_call_usage(
        prompt, model=model, max_tokens=max_tokens, timeout_s=timeout_s,
        system=system, max_retries=max_retries,
    ).text


def _client_call_usage(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    max_retries: Optional[int] = None,
) -> Completion:
    """The REST call, returning the reply with the response's usage."""
    import anthropic
    if max_retries is None:
        client = anthropic.Anthropic()
    else:
        client = anthropic.Anthropic(max_retries=max(0, int(max_retries)))
    kwargs: dict = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
        "timeout": timeout_s,
    }
    if system is not None:
        kwargs["system"] = system
    resp = client.messages.create(**kwargs)
    return _completion(_reply_text(resp), getattr(resp, "usage", None))


async def _sdk_call(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
) -> str:
    """claude_agent_sdk.query() call (cli / aws_bedrock schemes).

    Uses ``tools=[]`` so the subprocess has no tool access.
    ``tools=None`` (the default) would allow all tools; ``tools=[]``
    limits the set to none.
    """
    return (await _sdk_call_usage(
        prompt, model=model, max_tokens=max_tokens, timeout_s=timeout_s,
        system=system,
    )).text


async def _sdk_call_usage(
    prompt: str,
    *,
    model: str,
    max_tokens: int,
    timeout_s: float,
    system: Optional[str] = None,
    isolated: bool = False,
    effort: Optional[str] = None,
    cap_output: bool = False,
    persist_session: bool = True,
) -> Completion:
    """The SDK call, returning the reply with the SDK's usage block.

    ``isolated`` loads no settings, CLAUDE.md or MCP servers: with them a
    two-token prompt on this box wrote 162,000 tokens of cache.  It also
    stops the CLI's second model call, the one that writes a session title.

    The SDK has no ``max_tokens`` of its own, so it is ignored unless
    ``cap_output`` is set.  A capped reply is continued by the CLI a few
    times; when it still does not fit, the text so far is returned with
    ``stop_reason="max_tokens"``.

    The usage is read from one message only.  The result message's
    ``usage`` is the whole call's total; an assistant message's is that
    message's own, and adding the two would count the call twice.  The
    result message's block is used when the SDK sent one, the last
    assistant message's block when it did not.
    """
    import claude_agent_sdk
    from claude_agent_sdk import ClaudeAgentOptions

    extra: dict = {}
    if isolated:
        extra = dict(setting_sources=[], mcp_servers={},
                     extra_args={"strict-mcp-config": None},
                     cwd=tempfile.gettempdir(),
                     env={"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
    if not persist_session:
        extra["extra_args"] = {**extra.get("extra_args", {}),
                               "no-session-persistence": None}
    if effort:
        extra["effort"] = effort
    if cap_output:
        extra["env"] = {**extra.get("env", {}),
                        "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(max_tokens)}
    opts = ClaudeAgentOptions(
        max_buffer_size=16 * 1024 * 1024,  # SDK default is 1 MB (as wake.py)
        model=model,
        max_turns=1,
        tools=[],           # no tools; tools=None would allow all
        system_prompt=system or "",
        **extra,
    )

    text_parts: list[str] = []
    result_usage = None
    assistant_usage = None
    stop_reason = ""
    try:
        async with asyncio.timeout(timeout_s):
            async for msg in claude_agent_sdk.query(prompt=prompt, options=opts):
                if cap_output and getattr(msg, "error", None) == "max_output_tokens":
                    stop_reason = "max_tokens"  # its text is the error, not the reply
                    continue
                # Collect text from AssistantMessage content blocks.
                # Duck-typing: any message with a .content list of text-bearing
                # blocks counts — avoids a hard import of AssistantMessage type.
                content = getattr(msg, "content", None)
                usage = getattr(msg, "usage", None)
                if isinstance(content, list):
                    # A capped call also carries the CLI's own "resume" notes,
                    # in user messages (no model): they are not the reply.
                    if not cap_output or getattr(msg, "model", None):
                        for block in content:
                            if hasattr(block, "text") and not hasattr(block, "partial_json"):
                                text_parts.append(block.text)
                    if isinstance(usage, dict):
                        assistant_usage = usage
                elif isinstance(usage, dict):
                    # No content list and a usage block: the result message.
                    result_usage = usage
    except Exception:
        # The SDK raises after the last message of a reply that hit the cap.
        if not (stop_reason and text_parts):
            raise

    if not text_parts:
        raise ValueError("SDK call returned no assistant text")
    got = _completion("".join(text_parts), result_usage or assistant_usage)
    got.stop_reason = stop_reason
    return got
