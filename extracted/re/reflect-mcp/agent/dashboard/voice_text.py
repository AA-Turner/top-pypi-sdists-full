# @scry.entry
# id: code.voice-typed-no-call~ee2f43f5
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:overseer"
#   - "overseer"
#   - "topic:typed-input"
#   - "typed-input"
#   - "scope:dashboard"
#   - "dashboard"
#   - "gemini"
#   - "claude"
#   - "server-reply"
# summary: >
#   Typed messages to the Overseer with no call held (originator
#   directive 030e5934, 2026-12-19). POST /voice/text {text} is answered
#   by the dashboard itself, not by a voice provider: the Overseer's own
#   system prompt (with a no-call note) and its server-runnable tools
#   (ask_reflect, add_to_reflect_ask, list_reflect_asks, dashboard_help,
#   now, list_activity, read, mark_read, web_search, scry_sql on T1, query on T2) are sent
#   to Claude Haiku 4.5 (the Anthropic Messages API through the box's
#   credentials, CLAUDE_MODEL; originator bug report 2026-12-24: Gemini's
#   prepaid credits ran out and every typed line failed, though the voice
#   provider was ElevenLabs) with the conversation window as a background
#   note; tool calls run here and the final text comes back as {reply,
#   asks, model, usage, cost_usd, tools, steps} (steps: each tool call with
#   secrets left out, voice_steps). Each line is charged to the spend guard
#   under SPEND_PROVIDER, one "wake" per UTC day, so the cap in
#   agent/runtime/spend-caps.yaml is a cap per day. Gemini (generateContent,
#   MODEL) answers only when Claude failed before any tool ran and a
#   Gemini key is set; it is never the default. When no model answers the
#   line goes to reflect as one ask and the reply is the one plain line
#   FALLBACK_REPLY (the error goes to the log). The handoff row of a typed
#   ask carries the sending page's id (extra.page) so that page's mirror
#   does not draw it a second time. It names the typing user too
#   (extra.user), so the ask reads that user's weblabs. Nothing is
#   spoken and no provider session starts, whatever voice.provider the
#   user picked. The typed line and the reply go into the voice context
#   window, so a later call continues from them. Also: typed with no call, type without a
#   call, text reply, Overseer text mode, /voice/text, no voice session,
#   Claude Haiku typed reply, Anthropic tool use, anthropic-overseer-typed,
#   typed line daily cap, Gemini 402 RESOURCE_EXHAUSTED, duplicate Sent to
#   reflect row, generateContent function calling, replaces ElevenLabs
#   text-only conversation, Typing with no call needs the ElevenLabs
#   voice.
# rationale: >
#   Typing with no call only worked by opening a text-only ElevenLabs
#   conversation, so with Gemini Live selected a typed line was refused.
#   The originator asked that typed lines with no call be processed by
#   the dashboard and not read aloud, for any provider. On 2026-12-24 the
#   Gemini key's credits ran out and typed lines failed for a user who
#   never touches Gemini, so the dashboard's own Claude path answers.
# applies: >
#   changing how the Overseer answers typed lines with no call, changing
#   the model behind typed replies, adding a tool to typed replies,
#   debugging a typed line that got no reply
# seeded_questions:
#   - "Which model answers a typed Overseer message with no call?"
#   - "How does typing to the Overseer work with no call?"
#   - "typed no call /voice/text Claude Haiku"
#   - "Why did a typed line show two Sent to reflect rows?"
#   - "What caps the cost of typed Overseer lines?"
#   - "Why did my typed line get no reply?"
# @scry.entry.end
"""Typed lines with no call: answered by this server, as text."""
from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.request
from typing import Callable, Optional

from fastapi import Request

from agent.dashboard import voice_closed_questions

_log = logging.getLogger(__name__)

# The model that answers typed lines: Claude Haiku 4.5 through the box's
# Anthropic credentials (the same ones the ask title and router use), by
# the Messages API with tool use. List price used for the cost line and
# the spend guard: USD 1 per million input tokens and 5 per million
# output tokens (agent/lib/push_summary.py). Through the proxy login the
# marginal charge is nil; the figure is what the same call would cost on
# the paid API, and the cap counts it.
CLAUDE_MODEL = "claude-haiku-4-5"
CLAUDE_PRICE_PER_M = {"input": 1.00, "output": 5.00}
CLAUDE_MAX_TOKENS = 1024
# Spend guard (agent/lib/spend_guard.py): the dashboard counts every typed
# line as one "wake" per UTC day, so per_wake_cap in spend-caps.yaml is a
# cap per day. ESTIMATE_USD is the most one line can cost: MAX_ROUNDS
# requests of about 20,000 input and 1,000 output tokens.
SPEND_PROVIDER = "anthropic-overseer-typed"
ESTIMATE_USD = 0.15

# Gemini is the fallback, never the default. gemini-3.5-flash on the free-tier key (no charge on that tier). A
# stable name, not a preview: gemini-2.5-flash already refuses new users
# (404, 2026-12-19). Measured 2026-12-19: a plain reply 1.6 to 2.0 s and
# about 8,500 input tokens; a reply with one ask_reflect call 3.6 to
# 5.7 s and about 17,300 input tokens over two requests. Paid-tier price
# used for the cost line: USD 0.50 per million input tokens and 3.00 per
# million output tokens (unverified; Gemini Flash list price as
# remembered, not checked against ai.google.dev).
MODEL = "gemini-3.5-flash"
PRICE_PER_M = {"input": 0.50, "output": 3.00}
API = ("https://generativelanguage.googleapis.com/v1beta/models/"
       "{model}:generateContent")
TIMEOUT_S = 45
MAX_ROUNDS = 6
MAX_LINE_CHARS = 4000
# Gemini 3.x counts its thinking tokens against maxOutputTokens. With a
# limit of 1024 the model sometimes spent all of it thinking and sent no
# text (finishReason MAX_TOKENS), and the route answered 502 (seen
# 2026-12-20 at 04:30 twice and at 20:13; measured 2026-12-20: a 50-token
# limit gave only thoughts, thinkingLevel "low" cut thoughts 447 -> 339
# tokens). So thinking is set to low, the limit leaves room for it, and a
# MAX_TOKENS with no text is asked again once with a larger limit.
MAX_OUTPUT_TOKENS = 4096
RETRY_OUTPUT_TOKENS = 16384
THINKING_LEVEL = "low"
TYPED_PREFIX = "[TYPED]: "
# Plain lines, no error text: the reason goes to the log.
FALLBACK_REPLY = (
    "Couldn't reach the model, so I sent your line to reflect as an ask.")
FALLBACK_KEPT = (
    "The model gave no written answer, but your line already started an "
    "ask, so nothing was lost.")

# The Overseer's tools that make sense with no call. Music, hold and
# resume need a call and are left out.
TEXT_TOOLS = ("ask_reflect", "list_reflect_asks", "add_to_reflect_ask",
              "dashboard_help", "now", "claude_limits", "box_status", "wake_brief", "running_wakes", "channel_info", "track_config", "look_at_image", "list_activity", "read",
              "mark_read", "list_open_questions", "show_question",
              "answer_question", "withdraw_question",
              "web_search", "scry_sql", "query", "hypermock")

NOTE = """\
[TYPED, NO CALL] There is no call right now. The originator is typing \
to you in the dashboard's Overseer drawer, and your reply is shown there \
as text; it is not spoken. Every rule above still holds, and your tools \
work as in a call: when a typed line asks reflect for something, call \
ask_reflect as you would in a call. Write plain short replies, as you \
would say them. Music, hold and resume are not available with no call. \
A note that begins "[EARLIER IN THIS CONVERSATION]" holds the rows from \
before this line; it says "voice connection" but no call is up."""


# Added for a user whose page runs go commands (weblabs voice-go-to and
# voice-page-actions T1): the server has no page tool with no call, and the
# Overseer must not send a page request to reflect (design R11a, 4.1).
GO_NOTE = """\
You cannot change the page with no call: page_do and page_state are not \
available. When the originator asks you to open, show, filter or clear \
something on the dashboard, do not call ask_reflect for it. Say that a \
typed line starting with "go" does it without a call, and give the line, \
for example "go show blocked"."""


class TextReplyError(Exception):
    """The model could not be reached or gave no answer."""


def text_tools(tools) -> list[dict]:
    """The tools of a typed reply, in registry order."""
    return [t for t in tools if t.get("name") in TEXT_TOOLS]


def declarations(tools) -> list[dict]:
    """Gemini functionDeclarations for the registry entries ``tools``."""
    out = []
    for t in tools:
        decl = {"name": t["name"], "description": t.get("description", "")}
        params = t.get("parameters") or {}
        if params.get("properties"):
            decl["parametersJsonSchema"] = params
        out.append(decl)
    return out


def system_text(prompt: str) -> str:
    return prompt.rstrip() + "\n\n" + NOTE


def first_turn(line: str, note: Optional[str]) -> dict:
    """The user turn: the window's background note, then the typed line."""
    parts = []
    if note:
        parts.append({"text": note})
    parts.append({"text": TYPED_PREFIX + line})
    return {"role": "user", "parts": parts}


def cost_usd(usage: dict, model: str = CLAUDE_MODEL) -> float:
    """What the reply would cost at list price (USD)."""
    price = PRICE_PER_M if model == MODEL else CLAUDE_PRICE_PER_M
    return (usage.get("input", 0) * price["input"]
            + usage.get("output", 0) * price["output"]) / 1e6


def call_gemini(body: dict, key: str, model: str = MODEL,
                timeout_s: float = TIMEOUT_S) -> dict:
    """One generateContent request. Raises TextReplyError on failure."""
    req = urllib.request.Request(
        API.format(model=model), data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise TextReplyError(f"Gemini answered {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise TextReplyError(f"Gemini did not answer: {exc}") from exc


def _text_of(parts: list) -> str:
    return "".join(p.get("text", "") for p in parts
                   if isinstance(p, dict) and not p.get("thought")).strip()


def claude_tools(tools) -> list[dict]:
    """Anthropic tool definitions for the registry entries ``tools``. A
    tool with no arguments still gets the object schema Claude requires."""
    out = []
    for t in tools:
        params = t.get("parameters") or {}
        schema = dict(params) if params.get("properties") else {
            "type": "object", "properties": {}}
        schema.setdefault("type", "object")
        out.append({"name": t["name"], "description": t.get("description", ""),
                    "input_schema": schema})
    return out


def call_claude(*, system: str, messages: list, tools: list,
                model: str = CLAUDE_MODEL, max_tokens: int = CLAUDE_MAX_TOKENS,
                timeout_s: float = TIMEOUT_S,
                base_url: Optional[str] = None,
                auth_token: Optional[str] = None) -> dict:
    """One Anthropic Messages request with tools, through the box's
    credentials (bootstrap_reflect_credentials), no retries. With
    ``base_url`` and ``auth_token`` it goes to that provider's
    Anthropic-compatible endpoint instead (the look role), and the box's
    own credentials are not read or sent. Returns the
    reply as a dict: {content: [blocks], stop_reason, usage}. Raises
    TextReplyError on failure; the message holds the status or the
    exception type, never the response body (it goes to the log)."""
    who = "Claude"
    client_args: dict = {}
    if base_url:
        # Explicit auth_token: the SDK reads no credential from the
        # environment, so no Anthropic key reaches the provider.
        client_args = {"base_url": base_url, "auth_token": auth_token}
        who = model
    else:
        from agent.lib.credentials import bootstrap_reflect_credentials  # noqa: PLC0415
        bootstrap_reflect_credentials()
    import anthropic  # noqa: PLC0415
    kwargs: dict = {"model": model, "max_tokens": max_tokens, "system": system,
                    "messages": messages, "timeout": timeout_s}
    if tools:
        kwargs["tools"] = tools
    try:
        resp = anthropic.Anthropic(max_retries=0, **client_args).messages.create(**kwargs)
    except anthropic.APIStatusError as exc:
        _log.warning("voice_text: %s answered %s: %s", who.lower(), exc.status_code,
                     str(getattr(exc, "body", ""))[:300])
        raise TextReplyError(f"{who} answered {exc.status_code}") from exc
    except Exception as exc:  # noqa: BLE001 — network, timeout, no credentials
        _log.warning("voice_text: %s call failed: %r", who.lower(), exc)
        raise TextReplyError(f"{who} did not answer: {type(exc).__name__}") from exc
    usage = getattr(resp, "usage", None)
    return {
        "content": [b.model_dump() for b in resp.content],
        "stop_reason": resp.stop_reason,
        "usage": {k: int(getattr(usage, k, 0) or 0) for k in (
            "input_tokens", "output_tokens", "cache_creation_input_tokens",
            "cache_read_input_tokens")},
    }


def _claude_block(b: dict) -> dict:
    """A reply block as the API takes it back (no response-only fields)."""
    if b.get("type") == "tool_use":
        return {"type": "tool_use", "id": b.get("id"), "name": b.get("name"),
                "input": b.get("input") if isinstance(b.get("input"), dict) else {}}
    return {"type": "text", "text": b.get("text") or ""}


def answer(line: str, *, system: str, tools, note: Optional[str],
           run_tool: Callable[[str, dict], dict],
           call: Optional[Callable[..., dict]] = None,
           model: str = CLAUDE_MODEL, usage: Optional[dict] = None) -> dict:
    """The Overseer's text reply to one typed line, from Claude.

    Sends the prompt, tools and line; runs each tool call with
    ``run_tool(name, args)`` and sends the result back, until the model
    answers in text (at most MAX_ROUNDS rounds). ``usage`` is added to as
    the rounds go, so the caller has it when this raises. Returns {reply,
    tool_calls: [{name, args, result}], usage: {input, output}, model}.
    """
    call = call or call_claude
    usage = usage if usage is not None else {"input": 0, "output": 0}
    first = ([{"type": "text", "text": note}] if note else []) + [
        {"type": "text", "text": TYPED_PREFIX + line}]
    messages: list[dict] = [{"role": "user", "content": first}]
    defs = claude_tools(text_tools(tools))
    calls: list[dict] = []
    for _round in range(MAX_ROUNDS):
        data = call(system=system_text(system), messages=messages, tools=defs,
                    model=model, max_tokens=CLAUDE_MAX_TOKENS, timeout_s=TIMEOUT_S)
        u = data.get("usage") or {}
        usage["input"] += (int(u.get("input_tokens") or 0)
                           + int(u.get("cache_creation_input_tokens") or 0)
                           + int(u.get("cache_read_input_tokens") or 0))
        usage["output"] += int(u.get("output_tokens") or 0)
        blocks = [b for b in (data.get("content") or []) if isinstance(b, dict)]
        uses = [b for b in blocks if b.get("type") == "tool_use"]
        if not uses:
            text = "".join(b.get("text") or "" for b in blocks
                           if b.get("type") == "text").strip()
            if not text:
                raise TextReplyError(
                    f"Claude gave no text ({data.get('stop_reason')}).")
            return {"reply": text, "tool_calls": calls, "usage": usage,
                    "model": model}
        messages.append({"role": "assistant",
                         "content": [_claude_block(b) for b in blocks]})
        results = []
        for use in uses:
            name = str(use.get("name") or "")
            args = use.get("input") if isinstance(use.get("input"), dict) else {}
            try:
                result = run_tool(name, args)
                is_error = False
            except Exception as exc:  # noqa: BLE001 — the model reads it
                _log.exception("voice_text: tool %s failed", name)
                result, is_error = {"error": str(exc)}, True
            calls.append({"name": name, "args": args, "result": result})
            results.append({"type": "tool_result", "tool_use_id": use.get("id"),
                            "content": json.dumps(result, default=str),
                            **({"is_error": True} if is_error else {})})
        messages.append({"role": "user", "content": results})
    raise TextReplyError("The Overseer kept calling tools and did not answer.")


def answer_gemini(line: str, *, system: str, tools, note: Optional[str],
                  run_tool: Callable[[str, dict], dict], key: str,
                  call: Optional[Callable[..., dict]] = None,
                  model: str = MODEL) -> dict:
    """The fallback text reply to one typed line, from Gemini.

    Sends the prompt, tools and line; runs each function call with
    ``run_tool(name, args)`` and sends the result back, until the model
    answers in text (at most MAX_ROUNDS rounds). Returns {reply,
    tool_calls: [{name, args, result}], usage: {input, output}, model}.
    """
    call = call or call_gemini
    contents = [first_turn(line, note)]
    decls = declarations(text_tools(tools))
    body = {
        "systemInstruction": {"parts": [{"text": system_text(system)}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": MAX_OUTPUT_TOKENS,
                             "thinkingConfig": {"thinkingLevel": THINKING_LEVEL}},
    }
    if decls:
        body["tools"] = [{"functionDeclarations": decls}]
    calls: list[dict] = []
    usage = {"input": 0, "output": 0}
    retried = False
    _round = 0
    while _round < MAX_ROUNDS:
        _round += 1
        data = call(body, key, model)
        meta = data.get("usageMetadata") or {}
        usage["input"] += int(meta.get("promptTokenCount") or 0)
        usage["output"] += (int(meta.get("candidatesTokenCount") or 0)
                            + int(meta.get("thoughtsTokenCount") or 0))
        cands = data.get("candidates") or []
        content = (cands[0].get("content") if cands else None) or {}
        parts = content.get("parts") or []
        fcalls = [p["functionCall"] for p in parts
                  if isinstance(p, dict) and isinstance(p.get("functionCall"), dict)]
        if not fcalls:
            text = _text_of(parts)
            if not text:
                reason = cands[0].get("finishReason") if cands else "no candidate"
                if reason == "MAX_TOKENS" and not retried:
                    retried = True
                    body["generationConfig"]["maxOutputTokens"] = RETRY_OUTPUT_TOKENS
                    _round -= 1
                    continue
                raise TextReplyError(f"Gemini gave no text ({reason}).")
            return {"reply": text, "tool_calls": calls, "usage": usage,
                    "model": model}
        # The model's turn goes back as it came, thought signatures and all.
        contents.append({"role": "model", "parts": parts})
        answers = []
        for fc in fcalls:
            name = str(fc.get("name") or "")
            args = fc.get("args") if isinstance(fc.get("args"), dict) else {}
            try:
                result = run_tool(name, args)
            except Exception as exc:  # noqa: BLE001 — the model reads it
                _log.exception("voice_text: tool %s failed", name)
                result = {"error": str(exc)}
            calls.append({"name": name, "args": args, "result": result})
            answers.append({"functionResponse": {
                "name": name, "response": result if isinstance(result, dict)
                else {"result": result}}})
        contents.append({"role": "user", "parts": answers})
    raise TextReplyError("The Overseer kept calling tools and did not answer.")


def make_runner(*, user: str, ctrl: str, since_ts: float,
                jobs_fn: Callable[[], list[dict]],
                create_job_fn: Callable[..., str],
                add_fn: Optional[Callable[..., dict]],
                root, scry_mode: str, asks: list[str],
                page: str = "", ran: Optional[list] = None) -> Callable:
    """run_tool(name, args) for one typed line: each tool does what its
    server tool route does for a call. The id of every ask or addendum
    started is appended to ``asks``, the name of every tool run to
    ``ran``. ``page`` is the id of the page that typed the line; it goes
    on the ask so the handoff row of the record names that page. ``user``
    goes on the ask too: a typed line holds no call to name its user, and
    the ask's weblabs are read from it."""
    from agent.dashboard import voice_server_tools as st  # noqa: PLC0415
    from agent.dashboard import voice_tools as vt  # noqa: PLC0415

    extra = _typed_extra(user, page)

    def run(name: str, args: dict) -> dict:
        if ran is not None:
            ran.append(name)
        if name == "ask_reflect":
            text = str(args.get("text") or "").strip()[:st._TEXT_MAX_CHARS]
            if not text:
                return {"error": "text required"}
            refused = vt.control_token_problem(text)
            if refused:
                return {"error": refused}
            job_id = create_job_fn(ctrl, text, dict(extra))
            asks.append(job_id)
            return st.ask_answer(job_id, text)
        if name == "add_to_reflect_ask":
            text = str(args.get("text") or "").strip()[:st._TEXT_MAX_CHARS]
            if not text:
                return {"error": "text required"}
            if add_fn is None:
                return {"error": "addenda are off"}
            ask_id = st.clean_ask_id(args.get("ask_id"))
            target = next((j for j in jobs_fn() if j["job_id"] == ask_id), None)
            if target is None or (target.get("session_id")
                                  and target["session_id"] != ctrl):
                return {"added": False, "reason": st.NO_SUCH_ASK}
            if not st.asked_to_add(args.get("originator_asked_to_add")):
                return add_fn(ask_id, text, None, asked=False)
            refusal = st.new_topic_refusal(root, user, jobs_fn(), ask_id, text)
            if refusal is not None:
                return refusal
            out = add_fn(ask_id, text, {"via": "typed"})
            if out.get("added") and out.get("addendum_id"):
                asks.append(out["addendum_id"])
            return out
        if name == "list_reflect_asks":
            return st.ledger({"started_ts": since_ts,
                              "control_session_id": ctrl}, jobs_fn(), None, args)
        if name == "dashboard_help":
            from agent.dashboard import dashboard_help  # noqa: PLC0415
            return dashboard_help.answer()
        if name == "hypermock":
            from agent.dashboard import voice_hypermock  # noqa: PLC0415
            return voice_hypermock.tool(root, args)
        if name == "box_status":
            from agent.dashboard import voice_box_status  # noqa: PLC0415
            return voice_box_status.for_user(root, user, args.get("processes"))
        if name == "claude_limits":
            from agent.dashboard import voice_claude_limits  # noqa: PLC0415
            return voice_claude_limits.for_user(root, user)
        if name in ("list_open_questions", "show_question",
                    "answer_question", "withdraw_question"):
            from agent.dashboard import voice_questions  # noqa: PLC0415
            if name == "list_open_questions":
                return voice_questions.list_open(
                    root, args.get("limit"), args.get("text"))
            if name == "show_question":
                return voice_questions.show(root, args.get("question"))
            if name == "answer_question":
                return voice_questions.answer(
                    root, args.get("answer"), args.get("question"),
                    args.get("text"), args.get("confirmed"), ctrl)
            return voice_questions.withdraw(
                root, args.get("question"), args.get("reason"),
                args.get("why"))
        if name == "channel_info":
            from agent.dashboard import voice_channel_info  # noqa: PLC0415
            return voice_channel_info.for_user(
                root, user, str(args.get("channel") or ""))
        if name == "look_at_image":
            from agent.dashboard import voice_images  # noqa: PLC0415
            return voice_images.look(root, user, args.get("drop"),
                                     args.get("question") or "",
                                     args.get("file") or "")
        if name == "track_config":
            from agent.dashboard import voice_track_config  # noqa: PLC0415
            return voice_track_config.for_user(
                root, user, args.get("track"), args.get("parts"),
                args.get("key"))
        if name == "wake_brief":
            from agent.dashboard import voice_wake_brief  # noqa: PLC0415
            return voice_wake_brief.for_user(
                root, user, str(args.get("track") or ""), str(args.get("wake") or ""))
        if name == "running_wakes":
            from agent.dashboard import voice_running_wakes  # noqa: PLC0415
            return voice_running_wakes.for_user(
                root, user, str(args.get("track") or ""))
        if name == "now":
            from agent.dashboard import voice_now  # noqa: PLC0415
            return voice_now.for_user(root, user)
        if name in ("list_activity", "read", "mark_read"):
            from agent.dashboard import voice_activity  # noqa: PLC0415
            from agent.dashboard.core.paths import ProjectPaths  # noqa: PLC0415
            _status, body = voice_activity.run_tool(
                root, name, args, user=user, via="typed",
                receipts_path=ProjectPaths(root).read_receipts)
            return body
        if name == "web_search":
            from agent.dashboard import voice_web_search  # noqa: PLC0415
            return voice_web_search.search(str(args.get("query") or ""))
        if name == "scry_sql" and scry_mode == "T1":
            from agent.dashboard import voice_scry_sql  # noqa: PLC0415
            return voice_scry_sql.run(args.get("query"),
                                      voice_scry_sql.db_path(root))
        if name == "query" and scry_mode == "T2":
            from agent.dashboard import voice_query  # noqa: PLC0415
            from agent.dashboard import voice_scry_sql  # noqa: PLC0415
            return voice_query.run(args.get("question"),
                                   voice_scry_sql.db_path(root),
                                   log=voice_query.log_path(root))
        return {"error": f"{name} is not available with no call."}
    return run


def _typed_extra(user: str, page: str) -> dict:
    """What the record of an ask a typed line starts holds."""
    return {"via": "typed", **({"user": user} if user else {}),
            **({"page": page} if page else {})}


def fallback_reply(line: str, why: str, asks: list[str], ctrl: str,
                   create_job_fn: Callable[..., str],
                   page: str = "", user: str = "") -> Optional[dict]:
    """The answer when no model gave one: the typed line is never
    dropped. With no ask started by this line, it is sent to reflect word
    for word (the line already carries any attached drop path) and the
    reply says so in one plain line; with one already started, the reply
    says nothing was lost, and no second ask is made. ``why`` goes to the
    log, never into the reply. None only when the ask itself could not be
    made."""
    _log.warning("voice_text: no model answered: %s", why)
    if not asks:
        from agent.dashboard import voice_server_tools as st  # noqa: PLC0415
        from agent.dashboard import voice_tools as vt  # noqa: PLC0415
        if vt.control_token_problem(line):
            return None
        try:
            asks.append(create_job_fn(
                ctrl, line[:st._TEXT_MAX_CHARS], _typed_extra(user, page)))
        except Exception:  # noqa: BLE001 — the caller answers 502
            _log.exception("voice_text: fallback ask failed")
            return None
        reply = FALLBACK_REPLY
    else:
        reply = FALLBACK_KEPT
    return {"reply": reply, "tool_calls": [], "model": "fallback",
            "usage": {"input": 0, "output": 0}}


def day_identity(now: Optional[float] = None) -> dict:
    """The spend guard counts typed lines as one wake per UTC day, so the
    cap is a cap per day."""
    from datetime import datetime, timezone  # noqa: PLC0415
    day = datetime.fromtimestamp(now if now is not None else time.time(),
                                 timezone.utc).strftime("%Y-%m-%d")
    return {"track": "dashboard", "instance": 0, "wake": f"typed-{day}"}


def authorize_spend(root):
    """Ask the spend guard for one line's worth; TextReplyError when it
    refuses (the day's cap is reached, or the provider has no cap)."""
    from agent.lib import spend_guard  # noqa: PLC0415
    try:
        return spend_guard.authorize(
            SPEND_PROVIDER, ESTIMATE_USD, what="typed Overseer line",
            root=root, identity=day_identity())
    except spend_guard.SpendRefused as exc:
        raise TextReplyError(f"spend guard refused: {exc.reason}") from exc


def settle_spend(grant, usage: dict, root) -> None:
    """Log what the line cost; never raises."""
    from agent.lib import spend_guard  # noqa: PLC0415
    try:
        spend_guard.settle(grant.call_id, round(cost_usd(usage), 6), root=root)
    except Exception:  # noqa: BLE001 — the reply is not held for the log
        _log.exception("voice_text: spend settle failed")


def _gemini_key() -> str:
    """The key the Gemini Live provider uses (gemini_live.KEY_FILES)."""
    from agent.dashboard.voice_providers import gemini_live  # noqa: PLC0415
    return gemini_live.key()


def _answer_line(line: str, *, spec, note, runner, root, call, gemini_call,
                 key_fn, asks: list, ran: list, extra: str = ""):
    """Claude's answer to the line, or Gemini's when Claude failed before
    any tool ran. Returns (out, why): ``out`` is None when no model
    answered, and ``why`` says so for the log. Runs in a thread."""
    usage = {"input": 0, "output": 0}
    why = ""
    system = spec.system_prompt + ("\n\n" + extra if extra else "")
    try:
        grant = authorize_spend(root)
    except TextReplyError as exc:
        why = str(exc)
    else:
        try:
            return answer(line, system=system, tools=spec.tools,
                          note=note, run_tool=runner, call=call,
                          usage=usage), ""
        except TextReplyError as exc:
            why = str(exc)
        finally:
            settle_spend(grant, usage, root)
    _log.warning("voice_text: no reply from Claude: %s", why)
    # Gemini runs the tools again, so it is asked only when none ran: a
    # second ask_reflect would start a second ask for the one line.
    if asks or ran:
        return None, why
    try:
        key = (key_fn or _gemini_key)()
    except Exception:  # noqa: BLE001 — no Gemini set up
        key = ""
    if not key:
        return None, why
    try:
        return answer_gemini(line, system=system, tools=spec.tools,
                             note=note, run_tool=runner, key=key,
                             call=gemini_call), ""
    except TextReplyError as exc:
        _log.warning("voice_text: no reply from Gemini: %s", exc)
        return None, f"{why}; {exc}"


# A typed line waits for the reply to the one before it (per control
# session), so the window and the replies stay in order.
_locks: dict = {}


def _typed_steps(calls: list) -> list[dict]:
    """The steps of a typed reply's tool calls, logged as a server
    tool's are (voice_steps), with secrets left out. Never raises."""
    from agent.dashboard import voice_steps  # noqa: PLC0415
    steps = []
    for c in calls:
        try:
            args = c.get("args") or {}
            error = voice_steps.failure(200, c.get("result"))
            voice_steps.log_call(c["name"], args, error, "typed", 0)
            steps.append(voice_steps.step(c["name"], args, error))
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_text: step not recorded: %s", type(exc).__name__)
    return steps


def register_routes(app, authed_fn, denied_fn, *,
                    user_of: Callable, zone_of: Callable,
                    control_session_fn: Callable[[], str],
                    spec_fn: Callable[[str], object],
                    scry_mode: Callable[[str], str],
                    nato_mode: Optional[Callable[[str], str]] = None,
                    jobs_fn: Callable[[], list[dict]],
                    create_job_fn: Callable[..., str],
                    add_fn: Optional[Callable[..., dict]] = None,
                    key_fn: Optional[Callable[[], str]] = None,
                    call: Callable[..., dict] = None,
                    gemini_call: Optional[Callable[..., dict]] = None,
                    multi_pane: Optional[Callable[[str], bool]] = None,
                    page_go: Optional[Callable[[str], bool]] = None) -> None:
    """POST /voice/text {text} -> {reply, asks, model, usage, cost_usd},
    or {error} with 400 (no text). Claude answers; Gemini only when Claude
    failed before any tool ran and a Gemini key is set (``key_fn``). When
    no model gives an answer the line goes to reflect as one ask and the
    reply says so in a plain line (fallback_reply); 502 only when that ask
    cannot be made either. ``call`` replaces call_claude and
    ``gemini_call`` call_gemini (tests). ``multi_pane(user)`` says
    whether weblab voice-multi-pane is T1 for the user: only then is the
    optional ``page`` of the body (the sending page's id) stored as the
    ``origin`` of the typed rows. ``page_go(user)`` says whether the user's
    page runs go commands: GO_NOTE is then added to the prompt."""
    import asyncio  # noqa: PLC0415

    from fastapi.responses import JSONResponse  # noqa: PLC0415

    from agent.dashboard import voice_context  # noqa: PLC0415
    from agent.lib.root import resolve_project_root  # noqa: PLC0415


    @app.post("/voice/text")
    async def voice_text(request: Request):
        """A line typed to the Overseer with no call held."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        line = str((body or {}).get("text") or "").strip()[:MAX_LINE_CHARS] \
            if isinstance(body, dict) else ""
        if not line:
            return JSONResponse({"error": "text required"}, status_code=400)
        user = user_of(request)
        zone = zone_of(request)
        page = str(body.get("page") or "")[:120] \
            if isinstance(body, dict) and multi_pane is not None \
            and multi_pane(user) else ""
        ctrl = await asyncio.to_thread(control_session_fn)
        lock = _locks.setdefault(ctrl, asyncio.Lock())
        async with lock:
            rows = voice_context.load(ctrl)
            now = time.time()
            note = voice_context.context_note(
                voice_closed_questions.mark_rows(rows), now, zone)
            since = rows[0]["ts"] if rows else now - 6 * 3600
            voice_context.append(ctrl, [("you", line, now, "typed")],
                                 origin=page)
            scry = scry_mode(user)
            spec = (spec_fn(scry, nato_mode(user)) if nato_mode
                    else spec_fn(scry))
            asks: list[str] = []
            ran: list[str] = []
            root = resolve_project_root()
            runner = make_runner(
                user=user, ctrl=ctrl, since_ts=since, jobs_fn=jobs_fn,
                create_job_fn=create_job_fn, add_fn=add_fn,
                root=root, scry_mode=scry, asks=asks, page=page, ran=ran)
            t0 = time.monotonic()
            # Images attached to the line, described for the model (weblab
            # voice-look-at-page); the line reflect gets is unchanged.
            from agent.dashboard import voice_images, voice_look  # noqa: PLC0415
            seen = await asyncio.to_thread(
                voice_images.note_for, root, user, line, ctrl=ctrl, call=call)
            extras = [GO_NOTE] if page_go is not None and page_go(user) else []
            if voice_look.mode(root, None if user in ("", "local") else user) == "T1":
                extras.append(voice_look.IMAGES_PROMPT)
            out, why = await asyncio.to_thread(
                _answer_line, line + ("\n\n" + seen if seen else ""), spec=spec, note=note, runner=runner,
                root=root, call=call, gemini_call=gemini_call,
                key_fn=key_fn, asks=asks, ran=ran,
                extra="\n\n".join(extras))
            if out is None:
                out = fallback_reply(line, why, asks, ctrl, create_job_fn, page,
                                     user)
                if out is None:
                    return JSONResponse({"error": "The line could not be sent.",
                                         "asks": asks}, status_code=502)
            voice_context.append(ctrl, [("overseer", out["reply"],
                                         time.time(), "typed")], origin=page)
        ms = int((time.monotonic() - t0) * 1000)
        cost = round(cost_usd(out["usage"], out["model"]), 6)
        _log.info("voice_text: model=%s ms=%d in=%d out=%d tools=%s "
                  "list_price_usd=%.6f", out["model"], ms, out["usage"]["input"],
                  out["usage"]["output"],
                  ",".join(c["name"] for c in out["tool_calls"]) or "-", cost)
        return JSONResponse({
            "reply": out["reply"], "asks": asks, "model": out["model"],
            "usage": out["usage"], "cost_usd": cost, "ms": ms,
            "tools": [c["name"] for c in out["tool_calls"]],
            "steps": await asyncio.to_thread(_typed_steps, out["tool_calls"]),
            "control_session_id": ctrl,
        })
