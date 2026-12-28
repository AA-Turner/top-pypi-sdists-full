"""Chat REST endpoints."""

from __future__ import annotations

import base64
import logging

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel

from agntspace.infra.module_context import (
    ModuleContext,
    module_context_suffix,
    normalize_module_context,
)
from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])

# 25 MB hard cap on uploaded audio — roughly 20 minutes of Opus at 64 kbps,
# far beyond any reasonable push-to-talk session.
_MAX_AUDIO_BYTES = 25 * 1024 * 1024


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    quick_reply: bool = False
    # A1 (2026-09-02): answer as this bot (the CLI's --bot); a leading
    # "@Name" in the message routes the same way.
    agent_key: str | None = None
    module_context: ModuleContext | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    # A1: the bot that answered, when a bot did (None = the main agent).
    agent_key: str | None = None
    agent_name: str | None = None


class AttachmentOut(BaseModel):
    """A rendered image attachment on a persisted user message. ``data_url``
    is whatever the bubble's ``<img>`` loads: an inline base64 data URI for a
    web-chat upload (Cmd+K era — no separate asset fetch), or a same-origin
    ``/api/attachment/preview/…`` / ``/api/finance/photo/…`` URL for a photo a
    channel filed into the vault (2026-09-07)."""

    id: str = ""
    mime_type: str = "image/jpeg"
    data_url: str


class MessageOut(BaseModel):
    id: str = ""
    role: str
    content: str
    # Incremental-persist flag (2026-04-19). When True, the content is a
    # draft being written by an in-flight chat turn; the UI should render
    # a streaming cursor. Flipped to False once the turn finalizes OR on
    # the next turn start (a stale draft from a crashed previous turn).
    streaming: bool = False
    created_at: str = ""
    # Image attachments the user sent with this message (empty for most rows).
    attachments: list[AttachmentOut] = []
    # Message branching (2026-07-07). ``branch_count`` is how many sibling
    # assistant replies exist for this turn (1 = unbranched); ``branch_index``
    # is this active reply's 0-based position among them. The UI renders a
    # ``< n/m >`` switcher only when branch_count > 1.
    branch_index: int = 0
    branch_count: int = 1
    # The model that produced the reply and the bot that authored it (A1)
    # — both were read by the UI's rehydration but NEVER sent by this
    # model until A3 pass 2, so the bot chip vanished on reload.
    model: str | None = None
    execution_attempt_id: str | None = None
    model_source: str | None = None
    agent_key: str | None = None
    # A3: set when a ROUTINE posted the reply — {name, status}.
    routine: dict | None = None


@router.post("/chat", response_model=ChatResponse)
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    """Send a message and get a non-streaming response."""
    agent = request.app.state.agent
    memory = request.app.state.memory

    conv_id = body.conversation_id
    if not conv_id or not await memory.conversation_exists(conv_id):
        conv_id = await memory.create_conversation()

    # REST/CLI turns use the same saved choice, eligibility check and
    # requested-target attribution as the WebSocket chat composer. Resolve
    # before admitting the turn so a stale pin cannot silently use Auto.
    from agntspace.api.websocket.handler import _resolve_turn_model

    try:
        model_override = await _resolve_turn_model(request.app, memory, conv_id, None)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
    model_kwargs = {"model_override": model_override} if model_override else {}

    # Bot threads (A1): explicit agent_key, else a leading "@Name", else
    # the conversation's binding. An unknown bot is a 404, never a silent
    # fall-through to the main agent wearing that bot's name.
    _bot, _text, _stored = await _resolve_rest_agent(request, memory, conv_id, body)

    try:
        _provenance = {
            "kind": "chat",
            "source_channel": "rest",
        }
        if body.module_context:
            _provenance["module_context"] = normalize_module_context(body.module_context)
        if body.quick_reply:
            _provenance["quick_reply"] = True
        if _bot or body.module_context:
            _parts: list[str] = []
            async for _chunk in agent.chat_stream(
                conv_id, _text, provenance=_provenance, store_message=_stored, agent_key=_bot,
                system_suffix=module_context_suffix(body.module_context),
                quick_reply=body.quick_reply,
                **model_kwargs,
            ):
                if _chunk.replace_after is not None and _chunk.replace_after > 0:
                    _parts = ["".join(_parts)[:-_chunk.replace_after]]
                if _chunk.delta:
                    _parts.append(_chunk.delta)
            response = "".join(_parts)
        else:
            response = await agent.chat(
                conv_id, body.message, provenance=_provenance,
                quick_reply=body.quick_reply,
                **model_kwargs,
            )
    except Exception as exc:
        from agntspace.llm.base import LLMError

        if isinstance(exc, LLMError):
            log.error("LLM error in chat: %s", exc.user_message)
            response = f"⚠ {exc.user_message}"
        else:
            log.exception("Chat error")
            response = f"⚠ Error: {exc!s}"
    _bot_name = None
    if _bot:
        try:
            _bot_name = request.app.state.orchestrator.agents[_bot].name
        except Exception:
            _bot_name = _bot
    return ChatResponse(conversation_id=conv_id, message=response, agent_key=_bot, agent_name=_bot_name)


@router.get("/conversations")
async def list_conversations(request: Request, include_archived: bool = False) -> list[dict]:
    """List recent conversations. Pass include_archived=true to see archived chats."""
    memory = request.app.state.memory
    return await memory.list_conversations(include_archived=include_archived)


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    request: Request,
    conversation_id: str,
    before: str | None = None,
    limit: int = 100,
) -> dict:
    """Get a page of messages for a conversation — newest window, displayed
    oldest-first. Pass ``before=<created_at>`` (the oldest message currently
    loaded) to page further back into history. Returns ``{items, has_more}``
    so the UI can lazy-load older messages on scroll-to-top instead of the old
    silent 100-message cap. The streaming flag lets the UI render an in-flight
    cursor on draft assistant rows."""
    memory = request.app.state.memory
    # Fetch one extra to detect whether older messages remain beyond this page.
    from agntspace.api.private_access import direct_owner
    from agntspace.security.vault_privacy import strict_enabled
    contract = getattr(request.app.state, "contract", None)
    options = {}
    if strict_enabled(getattr(contract, "rules", None)) and direct_owner(request):
        options["owner_history"] = True
    rows = await memory.get_messages_detailed(conversation_id, limit=limit + 1, before=before, **options)
    has_more = len(rows) > limit
    # rows are oldest-first; the extra "peek" row is the oldest → drop it.
    page = rows[1:] if has_more else rows
    return {
        "items": [
            MessageOut(
                id=r["id"],
                role=r["role"],
                content=r["content"],
                streaming=r["streaming"],
                created_at=r["created_at"],
                attachments=[AttachmentOut(**a) for a in r.get("attachments", [])],
                branch_index=r.get("branch_index", 0),
                branch_count=r.get("branch_count", 1),
                model=r.get("model") or None,
                execution_attempt_id=r.get("execution_attempt_id") or None,
                model_source=r.get("model_source") or None,
                agent_key=r.get("agent_key") or None,
                routine=r.get("routine") or None,
            )
            for r in page
        ],
        "has_more": has_more,
    }


@router.get("/conversations/{conversation_id}/status")
async def conversation_status(request: Request, conversation_id: str) -> dict:
    """Return the live in-flight turn state for a conversation, or
    ``{"phase": "idle"}`` when no turn is running.

    The UI polls this every ~2 seconds while a conversation is open so
    it can render a "still working" indicator with the current phase
    (thinking / tool / streaming), the last tool name, and the number
    of tool calls attempted. When the phase flips to ``done``, the UI
    refreshes the messages list to pick up the finalized assistant
    reply. When it flips to ``error``, the UI surfaces the error text.
    ``note`` (2026-09-10) carries the LLM provider's last progress event for
    the current wait — a retry after a timeout, a fallback to another model
    — so the inline thinking bubble can say what the agent is waiting on.
    """
    registry = getattr(request.app.state, "turn_registry", None)
    if registry is None:
        return {"phase": "idle", "conversation_id": conversation_id}
    state = registry.get_status(conversation_id)
    if state is None:
        return {"phase": "idle", "conversation_id": conversation_id}
    return state.to_dict()


class EditMessageRequest(BaseModel):
    content: str


class EditMessageResponse(BaseModel):
    """Result of editing a user message.

    ``replay_text`` is what the UI should send over the WebSocket as a
    ``{regenerate: true}`` payload to get a fresh assistant reply against
    the truncated history. Returned here so the UI doesn't need to re-fetch.
    """

    message_id: str
    content: str
    truncated: int
    replay_text: str
    # Message branching (2026-07-07). The group id the regenerated reply should
    # join (echoed back on the WebSocket ``{regenerate: true}`` frame). None
    # when there was no prior reply to branch from.
    branch_group_id: str | None = None


@router.patch(
    "/conversations/{conversation_id}/messages/{message_id}",
    response_model=EditMessageResponse,
)
async def edit_message(
    request: Request,
    conversation_id: str,
    message_id: str,
    body: EditMessageRequest,
) -> EditMessageResponse:
    """Edit a user message as a new PROMPT VERSION (message branching Cut 2).

    Instead of rewriting in place + destroying the downstream turns, the old
    prompt + its entire subtree are preserved as an inactive sibling and the
    edited prompt becomes the new active version. The user navigates versions
    with ``< n/m >`` on the user bubble; switching restores the other version's
    subtree intact. The UI follows this call with ``{regenerate: true}`` over
    the WebSocket to produce a fresh reply against the edited prompt.

    Refuses non-user messages — agents cannot rewrite their own past output.
    Refuses empty content. Returns 404 when the message does not belong to this
    conversation (cross-conversation lookups must fail closed).
    """
    memory = request.app.state.memory
    new_content = body.content.strip()
    if not new_content:
        raise HTTPException(status_code=400, detail="Edited content is empty")

    target = await memory.get_message(conversation_id, message_id)
    if not target:
        raise HTTPException(status_code=404, detail="Message not found")
    if target["role"] != "user":
        raise HTTPException(
            status_code=400,
            detail="Only user messages can be edited",
        )

    result = await memory.branch_user_message(
        conversation_id, message_id, new_content,
    )
    if result is None:
        # Should be unreachable — get_message confirmed role=user above.
        raise HTTPException(status_code=500, detail="Edit failed")

    # branch_group_id in the response stamps the REGENERATED reply's sibling
    # group; an edit produces a fresh reply to the NEW prompt (not an assistant
    # sibling), so it stays None. The user-version group lives on the user rows
    # and surfaces via branch_index/branch_count on reload.
    return EditMessageResponse(
        message_id=result["new_message_id"],
        content=new_content,
        truncated=0,
        replay_text=result["replay_text"],
        branch_group_id=None,
    )


class RegenerateResponse(BaseModel):
    """Result of preparing a regenerate.

    The route only truncates the trailing assistant turn — the actual
    new reply is produced by the WebSocket ``{regenerate: true}`` flow
    so it streams to the client through the same channel as a normal
    chat reply.
    """

    message_id: str
    truncated: int
    replay_text: str
    # Message branching (2026-07-07). The group id the regenerated reply joins,
    # echoed back on the WebSocket ``{regenerate: true}`` frame so the fresh
    # reply becomes a sibling of the one it replaced. None when there was no
    # prior reply to branch from.
    branch_group_id: str | None = None


@router.post(
    "/conversations/{conversation_id}/regenerate",
    response_model=RegenerateResponse,
)
async def regenerate(
    request: Request, conversation_id: str,
) -> RegenerateResponse:
    """Branch the trailing assistant turn so the next WebSocket regenerate
    produces a fresh reply that becomes a *sibling* of the previous one.

    Finds the most recent ``role=user`` message, stamps the current reply into
    a branch group (``prepare_branch``), then SOFT-deletes everything strictly
    after it (the previous assistant reply + any tool traces) so the old reply
    survives as a navigable branch. Returns the prompt text + the group id the
    UI echoes over the WebSocket as ``{regenerate: true, branch_group_id}``.
    """
    memory = request.app.state.memory
    last_user = await memory.get_last_user_message(conversation_id)
    if not last_user:
        raise HTTPException(
            status_code=404,
            detail="No user message to regenerate from",
        )
    branch_group_id = await memory.prepare_branch(conversation_id, last_user["id"])
    truncated = await memory.delete_messages_after(
        conversation_id, last_user["id"], preserve=True,
    )
    return RegenerateResponse(
        message_id=last_user["id"],
        truncated=truncated,
        replay_text=last_user["content"],
        branch_group_id=branch_group_id,
    )


class BranchSwitchRequest(BaseModel):
    """Switch to a sibling reply by its 0-based ``index`` within the branch
    group of the currently-active reply (``message_id`` in the path)."""

    index: int


class BranchSwitchResponse(BaseModel):
    ok: bool
    active_message_id: str


@router.post(
    "/conversations/{conversation_id}/messages/{message_id}/branch",
    response_model=BranchSwitchResponse,
)
async def switch_branch(
    request: Request,
    conversation_id: str,
    message_id: str,
    body: BranchSwitchRequest,
) -> BranchSwitchResponse:
    """Switch the active branch to sibling ``index`` of ``message_id``'s group.

    ``message_id`` is the currently-active assistant reply (the one the UI is
    showing). The server resolves the group's siblings oldest-first, picks the
    one at ``index``, and makes it active (reactivating its own tool traces,
    deactivating the others). The UI then reloads the conversation.

    404 when the message doesn't exist / isn't branched; 400 when ``index`` is
    out of range; 409 when the branched turn is no longer the last turn (a
    later user message exists — Cut 1 only switches the trailing turn).
    """
    memory = request.app.state.memory
    siblings = await memory.list_branch_siblings(conversation_id, message_id)
    if not siblings:
        raise HTTPException(status_code=404, detail="Message is not branched")
    if body.index < 0 or body.index >= len(siblings):
        raise HTTPException(status_code=400, detail="Branch index out of range")
    target_id = siblings[body.index]["id"]
    ok = await memory.switch_active_branch(conversation_id, target_id)
    if not ok:
        raise HTTPException(
            status_code=409,
            detail="Cannot switch this branch (it is no longer the last turn)",
        )
    return BranchSwitchResponse(ok=True, active_message_id=target_id)


@router.patch("/conversations/{conversation_id}/archive")
async def archive_conversation(request: Request, conversation_id: str) -> dict:
    """Archive a conversation (hides from default list)."""
    memory = request.app.state.memory
    await memory.archive_conversation(conversation_id)
    return {"archived": True}


@router.patch("/conversations/{conversation_id}/unarchive")
async def unarchive_conversation(request: Request, conversation_id: str) -> dict:
    """Restore an archived conversation."""
    memory = request.app.state.memory
    await memory.unarchive_conversation(conversation_id)
    return {"archived": False}


class RenameRequest(BaseModel):
    title: str


@router.patch("/conversations/{conversation_id}/title")
async def rename_conversation(
    request: Request, conversation_id: str, body: RenameRequest
) -> dict:
    """Rename a conversation. Body: ``{"title": "..."}``. Overrides the
    LLM auto-title with the user's own label."""
    title = (body.title or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    title = title[:200]
    memory = request.app.state.memory
    # Rule 27 — a rename over an auto-generated title is a CORRECTION of the
    # titler, not merely an edit. `update_title` derives `user_override` from
    # the prior provenance rather than trusting this call site, and captures
    # the pair so the next auto-title moves toward the user's own style.
    await memory.update_title(conversation_id, title, source="user")
    # Rule 13 — a manual rename is a user action the agent should see.
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user_override",
                action="conversation_renamed",
                summary=f"Renamed a conversation to '{title}'",
                details={"conversation_id": conversation_id, "title": title},
                importance="low",
            )
        except Exception:
            pass
    return {"ok": True, "conversation_id": conversation_id, "title": title}


class PinRequest(BaseModel):
    pinned: bool = True


@router.patch("/conversations/{conversation_id}/pin")
async def pin_conversation(
    request: Request, conversation_id: str, body: PinRequest
) -> dict:
    """Pin or unpin a conversation. Body: ``{"pinned": true|false}``. Pinned
    threads sort to the top of the sidebar regardless of recency."""
    memory = request.app.state.memory
    await memory.set_pinned(conversation_id, body.pinned)
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user_override",
                action="conversation_pinned" if body.pinned else "conversation_unpinned",
                summary=f"{'Pinned' if body.pinned else 'Unpinned'} a conversation",
                details={"conversation_id": conversation_id, "pinned": body.pinned},
                importance="low",
            )
        except Exception:
            pass
    return {"ok": True, "conversation_id": conversation_id, "pinned": body.pinned}


def _compaction_view(comp: dict | None) -> dict | None:
    """The live summary as the UI and CLI show it (no internal signature)."""
    if comp is None:
        return None
    return {k: comp[k] for k in (
        "summary", "upto_message_id", "upto_created_at", "message_count",
        "keep", "source", "model", "created_at", "stale", "untrusted",
    )}


@router.get("/conversations/{conversation_id}/compaction")
async def get_conversation_compaction(request: Request, conversation_id: str) -> dict:
    """The conversation's summary of its older messages (ARMS Phase 5), or
    ``compaction: null``, plus its "always keep" setting. ``stale`` means the
    messages it covers changed since; a stale summary is not given to the agent."""
    memory = request.app.state.memory
    comp = await memory.get_compaction(conversation_id)
    keep = await memory.get_compaction_keep(conversation_id)
    return {"conversation_id": conversation_id, "compaction": _compaction_view(comp), "keep": keep}


class CompactRequest(BaseModel):
    keep: str | None = None


@router.post("/conversations/{conversation_id}/compact")
async def compact_conversation(request: Request, conversation_id: str, body: CompactRequest | None = None) -> dict:
    """Summarise the older part of a conversation now, keeping the newest
    messages verbatim. ``keep`` says what the summary must preserve and is
    saved as the conversation's "always keep" setting. The same pass as
    ``/compact`` in the chat."""
    from agntspace.memory.compaction import CompactionError

    agent = getattr(request.app.state, "agent", None)
    memory = request.app.state.memory
    if agent is None or not hasattr(agent, "compact_conversation"):
        raise HTTPException(status_code=503, detail={"reason": "agent_unavailable"})
    keep = ((body.keep if body else None) or "").strip()
    if keep:
        await memory.set_compaction_keep(conversation_id, keep)
    try:
        result = await agent.compact_conversation(conversation_id, keep=keep or None, source="user")
    except CompactionError as exc:
        raise HTTPException(status_code=409, detail={"reason": "compaction_failed", "message": exc.reason}) from exc
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="chat",
                action="conversation_compact_requested",
                summary="Asked for the conversation to be compacted" + (f", keeping: {keep}" if keep else ""),
                details={"conversation_id": conversation_id, "keep": keep, **result},
                importance="medium",
            )
            request.state.activity_recorded = True
        except Exception:
            pass
    comp = await memory.get_compaction(conversation_id)
    return {"ok": True, "conversation_id": conversation_id, "result": result, "compaction": _compaction_view(comp)}


class CompactionKeepRequest(BaseModel):
    keep: str = ""


@router.patch("/conversations/{conversation_id}/compaction-keep")
async def set_conversation_compaction_keep(
    request: Request, conversation_id: str, body: CompactionKeepRequest,
) -> dict:
    """Set (or clear, with "") what every summary of this conversation must keep."""
    memory = request.app.state.memory
    keep = body.keep.strip()
    if not await memory.set_compaction_keep(conversation_id, keep):
        raise HTTPException(status_code=404, detail={"reason": "unknown_conversation"})
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="chat",
                action="conversation_compaction_keep_set",
                summary=f"Summaries of a conversation should keep: {keep}" if keep else "Cleared what a conversation's summaries keep",
                details={"conversation_id": conversation_id, "keep": keep},
                importance="low",
            )
            request.state.activity_recorded = True
        except Exception:
            pass
    return {"ok": True, "conversation_id": conversation_id, "keep": keep}


@router.get("/conversations/{conversation_id}/cache")
async def get_conversation_cache(request: Request, conversation_id: str) -> dict:
    """Whether this conversation's cached prompt prefix is warm, and what the
    next message costs to resume it warm or cold (ARMS Phase 5). ``state`` is
    ``none`` before any cloud call and for a local model."""
    from agntspace.infra.timezone import now_local
    from agntspace.llm import cache_status

    tracker = getattr(request.app.state, "cost_tracker", None)
    if tracker is None:
        return {"conversation_id": conversation_id, "state": "none", "reason": "no_cost_log"}
    cfg = cache_status.load_config(getattr(request.app.state, "skills", None))
    return await cache_status.conversation_cache(tracker, cfg, conversation_id, now_local())


@router.get("/conversations/{conversation_id}/model")
async def get_conversation_model(request: Request, conversation_id: str) -> dict:
    """Return the per-conversation model override ("" = auto). Read-only —
    used by the chat composer picker to show the current pin on open."""
    memory = request.app.state.memory
    model = await memory.get_conversation_model(conversation_id)
    return {"conversation_id": conversation_id, "model": model or ""}


@router.patch("/conversations/{conversation_id}/model")
async def set_conversation_model(request: Request, conversation_id: str) -> dict:
    """Set (or clear) the per-conversation model override (free-model chat
    picker, slice 6a).

    Body: ``{"model": "provider/model"}`` to pin, or ``{"model": ""}`` /
    ``{"model": "auto"}`` to clear (back to the chat slot / configured model).
    The next chat turn on this conversation routes to the pinned model. A
    per-message ``effective_model`` over the WebSocket still overrides this.
    """
    memory = request.app.state.memory
    try:
        body = await request.json()
    except Exception:
        body = {}
    model = (body.get("model") or "").strip() if isinstance(body, dict) else ""
    if model.lower() == "auto":
        model = ""
    if model.startswith("runtime:"):
        raise HTTPException(
            status_code=409,
            detail="Subscription agents start through the governed task journey, not native chat.",
        )
    if model.startswith(("api:", "local:", "node:")):
        from agntspace.llm.target_catalog import model_from_target_id

        if model_from_target_id(model) is None:
            raise HTTPException(status_code=422, detail="Invalid model target identity")
    await memory.set_conversation_model(conversation_id, model)
    # Rule 13 — manual model pick is a user action the agent should see.
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="llm",
                action="conversation_model_set",
                summary=f"Chat model {'set to ' + model if model else 'reset to auto'}",
                details={"conversation_id": conversation_id, "model": model},
                importance="low",
            )
        except Exception:
            pass
    return {"ok": True, "conversation_id": conversation_id, "model": model}


async def _resolve_rest_agent(request: Request, memory, conv_id: str, body: ChatRequest):
    """(agent_key | None, text for the bot, store_message | None) for a REST turn."""
    from agntspace.text.mentions import load_addressing, parse_addressing

    orchestrator = getattr(request.app.state, "orchestrator", None)
    agents = getattr(orchestrator, "agents", {}) if orchestrator is not None else {}
    key = (body.agent_key or "").strip() or None
    text = body.message
    stored: str | None = None
    if key is None:
        roster = [(k, a.name) for k, a in agents.items()]
        addr = parse_addressing(text, roster, load_addressing(getattr(request.app.state, "skills", None)))
        if addr.agent_key:
            key, text, stored = addr.agent_key, (addr.body or text), body.message
            # B5: @Name brings the agent into the thread
            if key in agents:
                from agntspace.agent.group_thread import ensure_participant

                await ensure_participant(memory, conv_id, key, activity=getattr(request.app.state, "activity_logger", None))
        elif not addr.clear:
            try:
                key = (await memory.get_conversation_agent(conv_id) or "").strip() or None
            except Exception:
                key = None
    if key and key not in agents:
        raise HTTPException(status_code=404, detail={"reason": "unknown_agent", "agent_key": key})
    return key, text, stored


@router.get("/conversations/{conversation_id}/agent")
async def get_conversation_agent(request: Request, conversation_id: str) -> dict:
    """The bot this conversation is bound to ('' = main agent), with its name
    and job so a thread header can render without a second call."""
    memory = request.app.state.memory
    key = (await memory.get_conversation_agent(conversation_id) or "").strip()
    out = {"conversation_id": conversation_id, "agent_key": key, "name": "", "role": ""}
    orchestrator = getattr(request.app.state, "orchestrator", None)
    agent_def = getattr(orchestrator, "agents", {}).get(key) if (key and orchestrator is not None) else None
    if agent_def is not None:
        out["name"] = agent_def.name
        out["role"] = agent_def.role
    return out


@router.patch("/conversations/{conversation_id}/agent")
async def set_conversation_agent(request: Request, conversation_id: str) -> dict:
    """Bind a conversation to a bot (A1, 2026-09-02) — or unbind with
    ``{"agent_key": ""}``. Every later turn in the thread runs on that bot's
    persona, tools and model pin. Unknown or inactive bot → 404 with a reason.
    """
    memory = request.app.state.memory
    try:
        body = await request.json()
    except Exception:
        body = {}
    key = (body.get("agent_key") or "").strip() if isinstance(body, dict) else ""
    name = ""
    if key:
        orchestrator = getattr(request.app.state, "orchestrator", None)
        agent_def = getattr(orchestrator, "agents", {}).get(key) if orchestrator is not None else None
        if agent_def is None or agent_def.status != "active":
            raise HTTPException(
                status_code=404,
                detail={"reason": "unknown_agent" if agent_def is None else "inactive_agent", "agent_key": key},
            )
        name = agent_def.name
    await memory.set_conversation_agent(conversation_id, key)
    # Rule 13 — binding a thread to a bot is a user action the agent sees.
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="conversation_agent_bound" if key else "conversation_agent_cleared",
                summary=(f"Chat thread bound to agent {name or key}" if key
                         else "Chat thread handed back to the main agent"),
                details={"conversation_id": conversation_id, "agent_key": key},
                importance="low",
            )
        except Exception:
            pass
    return {"ok": True, "conversation_id": conversation_id, "agent_key": key, "name": name}


# ── group threads (bots B5, 2026-09-06) ────────────────────────────────
def _active_agents(request: Request) -> dict:
    orchestrator = getattr(request.app.state, "orchestrator", None)
    agents = getattr(orchestrator, "agents", {}) if orchestrator is not None else {}
    return {k: a for k, a in agents.items() if getattr(a, "status", "active") == "active"}


def _participants_view(request: Request, keys: list[str]) -> list[dict]:
    orchestrator = getattr(request.app.state, "orchestrator", None)
    agents = getattr(orchestrator, "agents", {}) if orchestrator is not None else {}
    out = []
    for key in keys:
        a = agents.get(key)
        out.append({"key": key, "name": getattr(a, "name", "") or key, "role": getattr(a, "role", "") or "",
                    "active": bool(a is not None and getattr(a, "status", "active") == "active")})
    return out


@router.get("/conversations/{conversation_id}/participants")
async def get_participants(request: Request, conversation_id: str) -> dict:
    """The thread's participants (join order) with names, plus the bound agent."""
    memory = request.app.state.memory
    keys = await memory.get_participants(conversation_id)
    bound = (await memory.get_conversation_agent(conversation_id) or "").strip()
    return {"conversation_id": conversation_id, "participants": _participants_view(request, keys), "agent_key": bound, "total": len(keys)}


@router.post("/conversations/{conversation_id}/participants/{agent_key}")
async def add_participant(request: Request, conversation_id: str, agent_key: str) -> dict:
    """Bring an agent into the thread (the button form of @Name)."""
    active = _active_agents(request)
    key = (agent_key or "").strip()
    if key not in active:
        raise HTTPException(status_code=404, detail={"reason": "unknown_agent", "agent_key": key, "agents": sorted(active)})
    memory = request.app.state.memory
    added = await memory.add_participant(conversation_id, key)
    keys = await memory.get_participants(conversation_id)
    return {"ok": True, "added": bool(added), "conversation_id": conversation_id, "participants": _participants_view(request, keys), "total": len(keys)}


@router.delete("/conversations/{conversation_id}/participants/{agent_key}")
async def remove_participant(request: Request, conversation_id: str, agent_key: str) -> dict:
    """Take an agent out of the thread. The bound agent (the default responder)
    is handed back with the agent route, not removed here."""
    memory = request.app.state.memory
    key = (agent_key or "").strip()
    removed = await memory.remove_participant(conversation_id, key)
    keys = await memory.get_participants(conversation_id)
    return {"ok": True, "removed": bool(removed), "conversation_id": conversation_id, "participants": _participants_view(request, keys), "total": len(keys)}


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(request: Request, conversation_id: str) -> dict:
    """Permanently delete a conversation and all its messages."""
    memory = request.app.state.memory
    await memory.delete_conversation(conversation_id)
    return {"deleted": True}


class FeedbackRequest(BaseModel):
    # "up" | "down" to rate, or null to retract a prior rating.
    rating: str | None = None


@router.post("/conversations/{conversation_id}/messages/{message_id}/feedback")
async def record_message_feedback(
    request: Request,
    conversation_id: str,
    message_id: str,
    body: FeedbackRequest,
) -> dict:
    """Record thumbs up/down feedback on an assistant reply.

    Wires a user quality signal into three places (Rule 13 + Rule 18):
      - ActivityLogger.record_feedback → the agent sees approval/rejection rates
      - TrustService.record_feedback    → Bayesian Beta(α,β) update on the
        "Chat quality" trust domain (good on up, redo on down)
      - DecisionLogger.record           → the /decisions audit trail

    Body: ``{"rating": "up" | "down" | null}``. ``null`` retracts a prior vote
    (logged, but the Beta update is not reversible so trust is left as-is — a
    documented limitation). Uncontracted: rating a reply is an observational
    user action, never trust-gated (Rule 18).
    """
    memory = request.app.state.memory
    target = await memory.get_message(conversation_id, message_id)
    if not target:
        raise HTTPException(status_code=404, detail="Message not found")
    if target["role"] != "assistant":
        raise HTTPException(status_code=400, detail="Only assistant replies can be rated")

    rating = (body.rating or "").strip().lower()
    if rating not in ("up", "down", ""):
        raise HTTPException(status_code=400, detail="rating must be 'up', 'down', or null")
    retracted = rating == ""

    activity = getattr(request.app.state, "activity_logger", None)
    # A3 (Rule 27): a thumbs-down on a ROUTINE's result is a correction the
    # bot's next run reads back — recorded, then surfaced as user_override.
    if rating == "down":
        try:
            learning = getattr(request.app.state, "routine_learning", None)
            detailed = await memory.get_messages_detailed(conversation_id, limit=500)
            row = next((r for r in detailed if r.get("id") == message_id), None)
            routine = (row or {}).get("routine")
            if learning is not None and routine:
                await learning.record_correction(
                    str((row or {}).get("agent_key") or ""), field="result",
                    before=str(target.get("content") or "")[:160], after="",
                    routine=str(routine.get("name") or ""),
                )
                if activity is not None:
                    activity.log(
                        category="user_override",
                        action="routine_result_rated",
                        summary=f"User rated a routine result down ({routine.get('name', '?')})",
                        details={"conversation_id": conversation_id, "message_id": message_id,
                                 "routine": routine.get("name", ""), "agent_key": (row or {}).get("agent_key", "")},
                        importance="medium",
                    )
        except Exception:
            logging.getLogger(__name__).debug("routine result correction failed", exc_info=True)
    # 1. Activity — the agent's feedback awareness (approval/rejection rates).
    if activity is not None:
        try:
            if retracted:
                activity.log(
                    category="feedback",
                    action="rating_cleared",
                    summary="User cleared a chat reply rating",
                    details={"conversation_id": conversation_id, "message_id": message_id},
                    importance="low",
                )
            else:
                activity.record_feedback(
                    "approval" if rating == "up" else "rejection",
                    context="Chat reply rating",
                    details={
                        "conversation_id": conversation_id,
                        "message_id": message_id,
                        "rating": rating,
                    },
                )
        except Exception:
            log.debug("message feedback activity record failed", exc_info=True)

    # 2. Trust — Bayesian update on the Chat quality domain. Retraction is a
    #    no-op here: a Beta update can't be cleanly reversed.
    if not retracted:
        trust = getattr(request.app.state, "trust_service", None)
        if trust is not None:
            try:
                await run_sync_service(trust.record_feedback, 
                    "Chat quality",
                    "good" if rating == "up" else "redo",
                    agent_key="chat",
                )
            except Exception:
                log.debug("message feedback trust record failed", exc_info=True)

    # 3. Decision — the audit trail (Rule 13/17).
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is not None:
        try:
            await decisions.record(
                actor="user",
                action_type="message_rated",
                action_target=f"message:{message_id}",
                triggered_by="chat_ui",
                rationale=(
                    "User cleared a chat reply rating"
                    if retracted
                    else f"User rated a chat reply {'helpful' if rating == 'up' else 'unhelpful'}"
                ),
                details={
                    "conversation_id": conversation_id,
                    "message_id": message_id,
                    "rating": rating or None,
                },
                trust_domain="Chat quality",
            )
        except Exception:
            log.debug("message feedback decision record failed", exc_info=True)

    return {"status": "recorded", "message_id": message_id, "rating": rating or None}


class SpeakRequest(BaseModel):
    text: str
    # Optional override; falls back to llm.speak.DEFAULT_VOICE.
    voice: str | None = None


@router.post("/speak")
async def speak(request: Request, body: SpeakRequest) -> Response:
    """Synthesize text-to-speech audio for chat replies + voice conversation.

    Returns ``audio/wav`` (fast local Pocket path — in-memory, no ffmpeg) or
    ``audio/mpeg`` (cloud voices, or Pocket via the legacy file pipeline). The
    browser plays both natively. Used by the chat UI's "▶ play this reply"
    toolbar button AND the dashboard cosmic voice loop (per-sentence
    streaming). The provider chain comes from the voice-conversation skill's
    voice.yaml (elevenlabs → openai → pocket → piper → pyttsx3); cloud
    providers without an API key on file are skipped silently.

    Hard caps: 4000 chars per call (≈30s of audio). Larger payloads are
    truncated, not rejected, so a clipped reply still plays.

    Returns 503 with a ``hint`` field when no TTS provider is installed —
    the UI can render the install command directly to the user.
    """
    from agntspace.llm.speak import (
        DEFAULT_VOICE,
        TTSUnavailable,
        synthesize_speech,
    )

    text = (body.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty text")

    voice = (body.voice or DEFAULT_VOICE).strip() or DEFAULT_VOICE

    try:
        audio, media_type = await synthesize_speech(
            text,
            voice=voice,
            # Thread the live SkillLoader (voice.yaml chain) + encrypted
            # credential store (cloud API keys) through from app.state.
            # getattr-defensive so bare test apps without either still work.
            skill_loader=getattr(request.app.state, "skills", None),
            credential_store=getattr(request.app.state, "credential_store", None),
        )
    except TTSUnavailable as exc:
        # Surface the install hint when present so the UI can suggest
        # `pip install agntspace[voice]`. Generic 503 otherwise.
        detail = str(exc)
        if exc.install_hint:
            detail = f"{detail}. Install with: {exc.install_hint}"
        raise HTTPException(status_code=503, detail=detail) from exc
    except Exception as exc:  # noqa: BLE001 — must never break the chat UI
        log.exception("Unexpected TTS failure")
        raise HTTPException(status_code=500, detail=f"TTS failed: {exc!s}") from exc

    return Response(
        content=audio,
        media_type=media_type,
        headers={
            # Audio is deterministic for (text, voice) but small enough
            # that disk caching isn't worth it. Tell the browser it can
            # cache for an hour so a user replaying the same reply twice
            # in a row doesn't re-synthesize.
            "Cache-Control": "private, max-age=3600",
        },
    )


@router.get("/speak/stream")
async def speak_stream(request: Request, text: str, voice: str | None = None) -> Response:
    """Stream TTS audio as a chunked WAV so an ``<audio src=...>`` element plays
    progressively — the first PCM chunk lands in ~83ms vs the ~600-900ms a full
    clause WAV costs (POST ``/api/speak``). This is the cosmic voice loop's
    first-audio latency win.

    GET (so a plain ``new Audio(url)`` HTMLAudioElement can consume it — staying
    inside Chromium's AEC reference path, unlike Web Audio). Pocket-only: when
    the resolved chain head isn't the local Pocket engine (cloud voice selected,
    or extra not installed), returns 503 so the client falls back to the full
    POST ``/api/speak`` blob path. Short clauses only (the cosmic loop streams
    sentence-by-sentence); ``text`` is capped like ``/api/speak``.
    """
    from fastapi.responses import StreamingResponse  # noqa: PLC0415 — only this route streams

    from agntspace.llm import voice_tts  # noqa: PLC0415 — optional heavy import (torch)
    from agntspace.llm.speak import (
        DEFAULT_VOICE,
        MAX_TEXT_CHARS,
        resolve_pocket_stream,
        sanitize_for_tts,
    )

    cleaned = sanitize_for_tts(text or "").strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Empty text")
    if len(cleaned) > MAX_TEXT_CHARS:
        cleaned = cleaned[:MAX_TEXT_CHARS]

    skill_loader = getattr(request.app.state, "skills", None)
    credential_store = getattr(request.app.state, "credential_store", None)
    streamable, pocket_voice = resolve_pocket_stream(skill_loader, credential_store)
    if not streamable:
        # Cloud voice or engine absent — the client retries the full blob path.
        raise HTTPException(status_code=503, detail="Streaming TTS unavailable (non-Pocket head)")

    chosen_voice = (voice or "").strip() or pocket_voice or DEFAULT_VOICE
    rate = voice_tts.sample_rate()

    async def _body():
        # Header first (44 bytes, streaming-length), then PCM frames as the
        # engine yields them. Any mid-stream engine error just closes the body;
        # the element plays whatever arrived (graceful) and the next clause
        # comes from a fresh request.
        yield voice_tts.streaming_wav_header(rate)
        try:
            async for chunk in voice_tts.stream_pcm(cleaned, chosen_voice):
                if chunk:
                    yield chunk
        except voice_tts.VoiceTTSUnavailable:
            return  # extra vanished mid-call — emit only what we have
        except Exception as exc:  # noqa: BLE001 — never 500 a started stream
            log.debug("speak/stream producer error: %s", exc)
            return

    return StreamingResponse(
        _body(),
        media_type="audio/wav",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/voice/engine")
async def voice_engine(request: Request) -> dict:
    """Which voice engine the cosmic loop should use, and why.

    Pure read. The frontend calls this on mount to decide between the local
    STT→LLM→TTS cascade (default, private) and the cloud OpenAI Realtime
    speech-to-speech bridge (opt-in, ~700ms, voice leaves the machine).

    ``engine`` is ``"realtime"`` ONLY when the operator opted in
    (voice.yaml realtime.enabled) AND an OpenAI key is on file — otherwise the
    cascade, with ``reason`` explaining why so the UI can prompt to fix it.
    """
    from agntspace.api.websocket.voice_realtime import (  # noqa: PLC0415
        _resolve_openai_key,
        resolve_enabled_override,
        resolve_realtime_config,
    )

    skill_loader = getattr(request.app.state, "skills", None)
    credential_store = getattr(request.app.state, "credential_store", None)
    settings_service = getattr(request.app.state, "settings_service", None)
    cfg = resolve_realtime_config(
        skill_loader, enabled_override=resolve_enabled_override(settings_service)
    )
    has_key = bool(_resolve_openai_key(credential_store))

    if cfg.enabled and has_key:
        engine, reason = "realtime", "ok"
    elif cfg.enabled and not has_key:
        engine, reason = "cascade", "no_openai_key"
    else:
        engine, reason = "cascade", "realtime_disabled"

    return {
        "engine": engine,
        "realtime_enabled": cfg.enabled,
        "has_openai_key": has_key,
        "model": cfg.model,
        "voice": cfg.voice,
        "reason": reason,
    }


class TranscribeResponse(BaseModel):
    text: str


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(request: Request, audio: UploadFile = File(...)) -> TranscribeResponse:
    """Transcribe a short audio blob recorded by the chat UI.

    Uses the same pipeline as WhatsApp voice notes
    (`agntspace.llm.transcribe.transcribe_audio`) — OpenAI Whisper API when
    a cloud key is available, local `whisper` as a fallback. The UI records
    with MediaRecorder (typically ``audio/webm`` in Chromium-based browsers,
    ``audio/mp4`` in Safari) and sends the blob as multipart form-data.
    """
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio upload")
    if len(audio_bytes) > _MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio file too large (max 25 MB)")

    mimetype = audio.content_type or "audio/webm"

    from agntspace.infra.config import get_settings
    from agntspace.llm.transcribe import NO_BACKEND_AVAILABLE, transcribe_audio

    settings = get_settings()
    api_key = settings.openai_api_key or None

    try:
        audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
        text = await transcribe_audio(audio_b64, mimetype, api_key=api_key)
    except Exception as exc:
        log.exception("Chat transcription failed")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {exc!s}") from exc

    if text == NO_BACKEND_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail=(
                "No transcription backend available. Install a local backend "
                "with `pip install faster-whisper` (recommended, ~100MB) or "
                "configure an OpenAI API key for cloud transcription."
            ),
        )

    # Backend ran but produced nothing — silent or non-speech audio.
    # Return 200 with empty text so the UI can show a gentle "no speech
    # detected" hint instead of treating it as a backend failure.
    return TranscribeResponse(text=(text or "").strip())
