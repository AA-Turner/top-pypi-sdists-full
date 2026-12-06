"""WebSocket handler for streaming chat."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
import uuid

from fastapi import WebSocket, WebSocketDisconnect

from agntspace.infra.module_context import module_context_suffix, normalize_module_context

log = logging.getLogger(__name__)

# P4.7 follow-up (2026-05-17) — chunk batching constants. Cloud LLMs emit
# 50-200 chunks/sec; without batching each chunk is a JSON-serialize +
# send_json + frame-lock cycle. Batching collapses 100+ syscalls/sec into
# ~30/sec while staying under the 50ms perception threshold so the user
# never sees a "stutter" in the chat reply.
#
# Time window: 25ms. UI's RAF batching is 16ms; 25ms means at most one
# batch coalesces per UI render frame. Smaller and we'd batch nothing in
# practice; larger and the chat starts to feel like it's "typing in
# bursts" instead of streaming.
#
# Char ceiling: 96. A typical English LLM chunk is 5-15 chars; 96 chars =
# 8-16 chunks per flush. Hard ceiling protects responsiveness if the time
# window is delayed by other awaits in the loop.
_CHUNK_BATCH_INTERVAL_SECONDS: float = 0.025  # arch:deterministic — UX perception floor
_CHUNK_BATCH_MAX_CHARS: int = 96  # arch:deterministic — responsiveness ceiling

# Image attachments (2026-07-07). Web-chat images are described via the vision
# provider (complete_vision auto-routes to a vision model); the displayed user
# bubble stays clean via the store_message seam, and the base64 rides in the
# message provenance so the bubble renders it + it survives reload. Caps keep
# the WS frame + DB row bounded (the client also downscales before send).
#
# 2026-08-21: the description note is ALSO persisted in provenance
# (``attachments_note``) because the LLM's copy of every user turn — the
# current one included — is assembled from the STORED row by
# ConversationMemory.get_context_messages (A4, 2026-07-21). Appending the
# note to ``user_message`` alone never reaches the chat model; the replay
# helper ``_replay_attachments_note`` re-attaches it at assembly time, this
# turn and every later turn, so the model keeps knowing about the image.
_MAX_ATTACHMENTS: int = 6  # arch:deterministic — bounded fan-in per turn
_VISION_TIMEOUT_S: float = 90.0  # arch:deterministic — per-turn vision-describe ceiling
_VISION_DESCRIBE_PROMPT: str = (  # arch:deterministic — image-context extraction prompt
    "Describe this image thoroughly and factually so it can be discussed "
    "without seeing it: objects, any visible text (transcribe it), people, "
    "layout, colors, and anything notable. Be concise but complete."
)

# Voice conversation mode (2026-06-12) — when the client payload carries
# ``voice: true`` (the dashboard's cosmic voice orb), the turn gets a
# per-turn system suffix shaping the reply for the EAR: short spoken
# sentences, no markdown, matched language. The suffix TEXT is strategy and
# lives in ``_meta/voice-conversation/config/voice.yaml`` (Rule 12); this
# constant is the deterministic safety net for missing/malformed YAML.
_VOICE_SUFFIX_FALLBACK: str = (  # arch:deterministic — fallback safety net when skill YAML is unavailable
    "# Voice Conversation Mode\n"
    "The user is SPEAKING to you and will HEAR your reply read aloud.\n"
    "- Answer in 1-3 short, natural spoken sentences.\n"
    "- Plain prose only: no markdown, no lists, no headings, no code, no links.\n"
    "- No emoji or special symbols. Match the user's language.\n"
    "- If the full answer needs structure, give the short spoken essence and "
    "offer to put the details in chat."
)


# Detached turns (2026-07-14) — a mid-turn client disconnect must NOT kill
# the turn. The 2026-07-14 incident: user sent a message, navigated to
# another page 8s later (SPA unmount closes the chat WS), the handler
# cancelled the in-flight generation, and the user came back to an empty
# draft row + "The reply did not complete". Instead, the turn DETACHES:
# generation runs to completion in the background, chat_stream persists the
# reply (its normal path), and the reconnect machinery that already exists
# (in_flight hello + background_result push + loadMessages-on-open) surfaces
# it. This set holds strong references so detached tasks aren't GC'd.
_DETACHED_TURN_TASKS: set[asyncio.Task] = set()


class _SocketSink:
    """Send-gate for one chat turn: swallows frames once the client detaches.

    The stream loop writes every frame through this seam so it never has to
    know whether the socket is still alive. Two ways to detach: the handler
    flips ``detached`` on WebSocketDisconnect, or a send failure flips it
    (socket died without a close frame). Either way generation continues —
    persistence is owned by ``chat_stream``, not the socket.
    """

    def __init__(self, websocket: WebSocket) -> None:
        self._websocket = websocket
        self.detached = False

    async def send_json(self, payload: dict) -> None:
        if self.detached:
            return
        try:
            await self._websocket.send_json(payload)
        except Exception:
            log.debug("chat sink: send failed — marking turn detached")
            self.detached = True


def _resolve_voice_suffix(app) -> str:
    """Resolve the voice-mode system suffix from the skill substrate.

    Reads ``reply_style_suffix`` from
    ``_meta/voice-conversation/config/voice.yaml`` via the SkillLoader so
    tuning the voice persona is a YAML edit (Rule 12). Every failure mode
    (no skill loader wired, missing file, malformed YAML, wrong shape)
    falls back to the deterministic constant — voice mode must never
    break the chat turn.
    """
    try:
        skills = getattr(app.state, "skills", None)
        if skills is not None:
            cfg = skills.load_skill_config_file("voice-conversation", "voice.yaml")
            if isinstance(cfg, dict):
                suffix = cfg.get("reply_style_suffix")
                if isinstance(suffix, str) and suffix.strip():
                    return suffix.strip()
    except Exception:
        log.debug("voice suffix resolution failed", exc_info=True)
    return _VOICE_SUFFIX_FALLBACK


async def _flush_chunk_buffer(
    sink: _SocketSink,
    buffer: list[str],
    *,
    done: bool,
    model: str = "",
    stopped: bool = False,
) -> None:
    """Send accumulated chunk deltas as ONE WS frame (through the sink).

    No-op when buffer is empty AND not done. When done=True with empty
    buffer, still sends the terminal frame (UI's finalizeLastMessage
    gates on done=True).

    ``stopped`` (2026-07-06) — set on the terminal frame when the user
    interrupted the turn via the Stop button. Lets the UI mark the reply
    as stopped-by-user rather than a clean completion. Omitted when False
    so older clients see byte-identical frames.

    ``model`` (2026-05-23) — when set on the final (done=True) frame,
    carries the LLM model id that produced this turn. UI stamps it on
    the streaming message + renders a per-message chip ("via gpt-5.4"
    / "via local · qwen2.5:14b"). Empty string omits the field so
    older clients see byte-identical pre-2026-05-23 frames.

    Module-level helper (not nested in the WS loop) so closures don't
    capture loop-iteration state — keeps ruff B023 quiet.
    """
    if not buffer and not done:
        return
    delta = "".join(buffer)
    buffer.clear()
    payload: dict = {
        "type": "chunk",
        "delta": delta,
        "done": done,
    }
    if done and model:
        payload["model"] = model
    if done and stopped:
        payload["stopped"] = True
    await sink.send_json(payload)


def _is_cloud_chat_model(value: str) -> bool:
    """True when a chat override names a non-local (cloud) concrete model.
    Local-safe: ``ollama/*``, tier names, ``auto``/empty are NOT cloud."""
    v = (value or "").strip().lower()
    if not v or v in ("auto", "inherit", "fast", "capable", "reasoning"):
        return False
    return not v.startswith("ollama/")


async def _resolve_turn_agent(app, memory, conversation_id: str, text: str) -> tuple[str | None, str]:
    """Which bot answers THIS turn, and the text it should see (A1, 2026-09-02).

    Precedence: a leading ``@Name`` routes this ONE turn (the web chat is not
    sticky — it has a sidebar) > the conversation's bound ``agent_key`` >
    None (the main agent). ``@main`` (or an alias) sends one turn to the
    main agent inside a bound thread. Never raises.
    """
    from agntspace.text.mentions import load_addressing, parse_addressing

    orchestrator = getattr(app.state, "orchestrator", None)
    try:
        roster = [(k, a.name) for k, a in orchestrator.agents.items()] if orchestrator else []
    except Exception:
        roster = []
    addr = parse_addressing(text or "", roster, load_addressing(getattr(app.state, "skills", None)))
    if addr.clear:
        return None, addr.body or text
    if addr.agent_key:
        # B5: @Name brings the agent into the thread (an active one only)
        if orchestrator is not None and addr.agent_key in getattr(orchestrator, "agents", {}):
            from agntspace.agent.group_thread import ensure_participant

            await ensure_participant(memory, conversation_id, addr.agent_key, activity=getattr(app.state, "activity_logger", None))
        return addr.agent_key, addr.body or text
    try:
        bound = (await memory.get_conversation_agent(conversation_id) or "").strip()
    except Exception:
        bound = ""
    if bound and orchestrator is not None and bound in getattr(orchestrator, "agents", {}):
        return bound, text
    return None, text


async def _resolve_turn_model(app, memory, conversation_id: str, payload_model: str | None) -> str | None:
    """Resolve the per-turn chat model override (free-model 6a + 6b).

    Precedence: payload ``effective_model`` > this conversation's saved default
    > global ``[ui].default_chat_model`` > None (fall through to the chat slot /
    configured model). ``auto``/empty at any layer falls to the next.

    H6 (privacy): under contract ``privacy_mode=local``, a CLOUD value from ANY
    layer — including a stale/global default set before privacy was enabled — is
    dropped to None so it can never route off-device. Local mode then resolves
    to the local stack as usual. Never raises.
    """
    from agntspace.llm.attribution import set_requested_target, set_selected_target

    set_requested_target("")
    set_selected_target("")
    val = (payload_model or "").strip()
    if not val or val.lower() == "auto":
        try:
            val = await memory.get_conversation_model(conversation_id)
        except Exception:
            val = ""
    if not val or val.lower() == "auto":
        try:
            ss = getattr(app.state, "settings_service", None)
            val = (ss.get_value("ui", "default_chat_model", "") or "").strip() if ss is not None else ""
        except Exception:
            val = ""
    val = (val or "").strip()
    if not val or val.lower() == "auto":
        return None
    # Jev is an explicit, audited orchestration request, not a provider model.
    # The Agent resolves it after assignment pins and contract constraints are
    # known, so it must never be classified as a cloud model here.
    if val.lower() == "jev":
        return "jev"
    stable_target = val.startswith(
        ("api:", "subscription:", "local:", "runtime:", "node:")
    )
    if stable_target:
        if val.startswith("subscription:"):
            from agntspace.agent_execution.feature import subscription_backend_enabled

            if not subscription_backend_enabled(
                getattr(app.state, "settings", None), "codex"
            ):
                raise ValueError("subscription_agents_disabled")
        from agntspace.api.routes.llm_status import model_catalog_snapshot
        from agntspace.llm.selection_policy import (
            ModelSelectionService,
            SelectionConstraints,
            SelectionRefused,
            SelectionSelectors,
        )

        # A test/embedding host may provide the same side-effect-free snapshot
        # directly. Production builds it from current provider, Ollama, paired
        # node and subscription-account observations. No inference probe runs.
        supplied = getattr(app.state, "model_target_catalog", None)
        if callable(supplied):
            snapshot = supplied()
            if hasattr(snapshot, "__await__"):
                snapshot = await snapshot
            targets = list(snapshot)
        else:
            targets = list((await model_catalog_snapshot(app)).get("targets") or [])
        contract = getattr(app.state, "contract", None)
        local_only = bool(
            contract is not None
            and getattr(getattr(contract, "rules", None), "privacy_mode", "cloud")
            == "local"
        )
        selector = getattr(app.state, "model_selection", None) or ModelSelectionService()
        try:
            receipt = await selector.select(
                targets=targets,
                selectors=SelectionSelectors(explicit=val),
                constraints=SelectionConstraints(
                    allowed_locations=(
                        frozenset({"this_machine", "remote_node"})
                        if local_only
                        else frozenset(
                            {"cloud", "this_machine", "remote_node", "unknown"}
                        )
                    ),
                    allowed_billing=frozenset(
                        {"api", "subscription", "free", "unknown"}
                    ),
                ),
            )
        except SelectionRefused as exc:
            raise ValueError(exc.reason_code) from exc
        # Runtime targets are absent/ineligible in the native catalogue path;
        # never reinterpret one as an API model or silently fall back.
        if receipt.actual_target_id.startswith("runtime:"):
            raise ValueError("subscription_runtime_requires_execution_journey")
        set_requested_target(receipt.actual_target_id)
        set_selected_target(receipt.actual_target_id)
        val = receipt.actual_model
    try:
        contract = getattr(app.state, "contract", None)
        if (
            contract is not None
            and getattr(contract.rules, "privacy_mode", "cloud") == "local"
            and _is_cloud_chat_model(val)
        ):
            return None
    except Exception:
        pass
    return val


async def ws_chat_handler(websocket: WebSocket, conversation_id: str) -> None:
    """Handle a WebSocket chat connection.

    Protocol:
    - Client sends: {"message": "user text"}
    - Server sends: {"type": "chunk", "delta": "text", "done": false}
    - Server sends: {"type": "chunk", "delta": "", "done": true} on completion
    - Server sends: {"type": "title", "title": "..."} after auto-titling
    """
    await websocket.accept()
    agent = websocket.app.state.agent
    memory = websocket.app.state.memory

    # Conversation row is created lazily on first add_message — opening a WS
    # without sending anything must not leave an empty row behind.

    log.info("WebSocket connected: conversation=%s", conversation_id)

    # P3.2 — Auto-resume hello handshake (Hermes-borrow).
    # If the user already had a chat turn in flight when this WS connected
    # (e.g. a reconnect after a network blip while the agent was processing
    # a slow tool call), the TurnRegistry will show phase != "idle" for
    # this conversation. Send the current state so the UI can render the
    # "still working" indicator immediately instead of polling the status
    # endpoint to discover it. Fail-soft: missing registry / broken state
    # → skip the hello, fall through to the normal receive-loop.
    try:
        registry = getattr(websocket.app.state, "turn_registry", None)
        if registry is not None:
            state = registry.get_status(conversation_id)
            if state is not None:
                await websocket.send_json({
                    "type": "in_flight",
                    "state": state.to_dict(),
                })
    except Exception:
        log.debug("WS hello handshake failed", exc_info=True)

    # Background delegation re-entry: register this socket so a detached
    # dispatch finishing mid-session can push a "background_result" frame
    # (the UI reloads messages on it). Unregistered in the finally below.
    chat_sockets = getattr(websocket.app.state, "chat_sockets", None)
    if chat_sockets is not None:
        chat_sockets.register(conversation_id, websocket)

    # P4.4 — fire predictive context prefetch (fire-and-forget). Pre-warms
    # the per-conversation cache slots (budget, recent messages, in-focus
    # artifact) so the first chat turn after this connect reads from
    # cache instead of SQLite. The prefetch runs in the background; we
    # never await it — if the user sends a message before prefetch
    # completes, the chat path will fall through to live fetch as
    # before. Fail-soft: missing cache, fetch failures, prefetch
    # exception → no impact on the chat path.
    try:
        prefetch_cache = getattr(websocket.app.state, "prefetch_cache", None)
        if prefetch_cache is not None:
            asyncio.create_task(prefetch_cache.prefetch(conversation_id))
    except Exception:
        log.debug("WS prefetch dispatch failed", exc_info=True)

    pending_raw: str | None = None
    try:
        while True:
            raw = pending_raw if pending_raw is not None else await websocket.receive_text()
            pending_raw = None
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            # Keepalive ping from client
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            # A stop frame with no turn in flight (e.g. it landed just after
            # the turn finished) is a no-op — the streaming loop consumes
            # stop frames while a turn is actively streaming.
            if data.get("type") == "stop":
                continue

            # Regenerate path — the client just hit Try-again on the last
            # assistant reply, OR it just edited a user message via PATCH.
            # The REST route already truncated everything after the target
            # user message; we only need to produce a fresh reply against
            # the truncated history without inserting a new user row.
            #
            # Resolution rules:
            #   1. If the client passes ``message`` (the replay text from
            #      the REST response), use it. Cheaper — no extra DB read.
            #   2. Otherwise look up the last user message ourselves so
            #      raw ``{regenerate: true}`` works as a one-shot signal.
            #   3. If no user message exists at all, surface an error so
            #      the UI can recover (it's a bug, not a normal path).
            is_regenerate = bool(data.get("regenerate"))
            # Message branching (2026-07-07). On a regenerate the client echoes
            # the branch_group_id the REST route minted so the fresh reply
            # becomes a sibling of the one it replaced. Empty/absent → the reply
            # is unbranched (normal turn or a regenerate with no prior reply).
            _branch_group_id: str | None = (
                (data.get("branch_group_id") or None) if is_regenerate else None
            )
            # Image attachments ride on a fresh user turn only (never regenerate).
            _raw_attachments: list = [] if is_regenerate else (data.get("attachments") or [])
            if is_regenerate:
                user_message = data.get("message", "").strip()
                if not user_message:
                    last = await memory.get_last_user_message(conversation_id)
                    if not last:
                        await websocket.send_json({
                            "type": "error",
                            "message": "No user message to regenerate from",
                        })
                        continue
                    user_message = last["content"]
            else:
                user_message = data.get("message", "").strip()
                if not user_message and not _raw_attachments:
                    await websocket.send_json({"type": "error", "message": "Empty message"})
                    continue

            # Cross-process voice priority (2026-06-15 cosmic-voice). Stamp
            # the shared user-active marker at the START of the turn so the
            # SCHEDULER process's background-work defer gates yield the local
            # 14b model while this turn is in flight. Total — never blocks
            # the turn if the monitor is unwired / FS errors.
            try:
                _uam = getattr(websocket.app.state, "user_activity_monitor", None)
                if _uam is not None:
                    _uam.mark_active()
            except Exception:
                pass

            # Voice conversation mode — per-turn reply shaping for spoken
            # turns. Per-turn only: typed turns in the same conversation
            # keep full markdown replies.
            _voice = bool(data.get("voice"))
            _voice_suffix = _resolve_voice_suffix(websocket.app) if _voice else ""
            _voice_suffix += module_context_suffix(data.get("module_context"))

            # free-model (6a + 6b) — per-turn chat model override. Precedence +
            # the H6 privacy cloud-drop live in _resolve_turn_model (testable).
            try:
                _model_override = await _resolve_turn_model(
                    websocket.app,
                    memory,
                    conversation_id,
                    data.get("effective_model"),
                )
            except ValueError as exc:
                reason_code = str(exc) or "model_target_ineligible"
                await websocket.send_json({
                    "type": "error",
                    "code": reason_code,
                    "message": (
                        "The selected model is not currently eligible. "
                        "Choose another ready model or refresh My Models."
                    ),
                    "recoverable": True,
                })
                continue
            # Bot threads (A1): "@Name …" routes this turn; a bound thread
            # routes every turn. The stored user text keeps the address the
            # user typed; the bot sees the body.
            _turn_agent, _turn_text = await _resolve_turn_agent(
                websocket.app, memory, conversation_id, user_message,
            )
            _turn_agent_name = ""
            if _turn_agent:
                try:
                    _turn_agent_name = websocket.app.state.orchestrator.agents[_turn_agent].name
                except Exception:
                    _turn_agent_name = _turn_agent
            # Apply the strip NOW, before the attachment block appends its image
            # description to user_message; the address is remembered so the
            # stored transcript keeps what the user typed.
            _addressed_original: str | None = None
            if _turn_text != user_message:
                _addressed_original = user_message
                user_message = _turn_text

            try:
                _provenance = {
                    "kind": "chat_stream_regenerate" if is_regenerate else "chat_stream",
                    "source_channel": "websocket",
                }
                _quick_reply = data.get("quick_reply") is True
                if _quick_reply:
                    _provenance["quick_reply"] = True
                _module_context = normalize_module_context(data.get("module_context"))
                if _module_context:
                    _provenance["module_context"] = _module_context
                # Image attachments → describe via the vision provider so the
                # agent can reason about the image THIS turn, and carry the
                # base64 in provenance for the bubble + reload. store_message
                # keeps the persisted/displayed user text clean.
                _store_message: str | None = None
                if _raw_attachments:
                    from agntspace.llm.base import ImageContent

                    _imgs: list = []
                    _att_prov: list[dict] = []
                    for _a in _raw_attachments[:_MAX_ATTACHMENTS]:
                        _b64 = (_a.get("data") or "").strip() if isinstance(_a, dict) else ""
                        if not _b64:
                            continue
                        _mt = _a.get("media_type") or "image/jpeg"
                        _imgs.append(ImageContent(base64_data=_b64, media_type=_mt))
                        _att_prov.append(
                            {"id": uuid.uuid4().hex, "kind": "image", "media_type": _mt, "data": _b64}
                        )
                    if _att_prov:
                        _provenance["attachments"] = _att_prov
                        _clean = user_message
                        # File bytes + delivery ledger BEFORE the tool loop
                        # (2026-10-10 / B3 web parity). Without this,
                        # route_attachment(when="last") always returned
                        # no_recent_attachment — web never called
                        # record_delivery the way Telegram does. Caption /
                        # directive resolve here so "add this to project X"
                        # + image in one turn lands in the project inbox;
                        # the agent can still re-file via when="last".
                        try:
                            from agntspace.channels.attachment_routing import (
                                collect_candidates,
                            )
                            from agntspace.channels.web_attachments import (
                                materialize_web_attachments,
                            )

                            _router = getattr(
                                websocket.app.state, "attachment_router", None,
                            )
                            _paths = getattr(
                                websocket.app.state, "vault_paths", None,
                            )
                            _cands: dict = {}
                            try:
                                _cands = await asyncio.to_thread(
                                    collect_candidates,
                                    project_service=getattr(
                                        websocket.app.state, "project_service", None,
                                    ),
                                    kb_service=getattr(
                                        websocket.app.state, "kb_service", None,
                                    ),
                                ) or {}
                            except Exception:
                                log.debug(
                                    "web attachment candidate collection failed",
                                    exc_info=True,
                                )
                            _filed = await asyncio.to_thread(
                                materialize_web_attachments,
                                conversation_id=conversation_id,
                                caption=_clean,
                                attachments=_raw_attachments,
                                router=_router,
                                vault_paths=_paths,
                                candidates=_cands,
                                max_attachments=_MAX_ATTACHMENTS,
                            )
                            if _filed:
                                _provenance["filed_attachments"] = [
                                    {
                                        "filename": f.filename,
                                        "logical_path": f.logical_path,
                                        "destination": f.destination,
                                        "target": f.target,
                                        "target_label": f.target_label,
                                        "source": f.source,
                                    }
                                    for f in _filed
                                ]
                        except Exception:
                            log.exception(
                                "web attachment materialize failed — "
                                "continuing with vision-only path",
                            )
                        _desc = ""
                        # Route the describe to the model the TURN itself
                        # resolves to, when that model can see — the shared
                        # rule in llm/vision_route.py (also used by the
                        # channel attachment-intent describe; one rule, no
                        # drift). Failure paths → None → provider default.
                        from agntspace.llm.vision_route import resolve_turn_vision_model
                        _vision_route = resolve_turn_vision_model(
                            getattr(agent, "_model_router", None)
                        )
                        try:
                            _vresp = await asyncio.wait_for(
                                agent._llm.complete_vision(
                                    prompt=_VISION_DESCRIBE_PROMPT,
                                    images=_imgs,
                                    model=_vision_route,
                                ),
                                timeout=_VISION_TIMEOUT_S,
                            )
                            _desc = (getattr(_vresp, "content", "") or "").strip()
                        except Exception as _exc:  # vision unavailable/slow → degrade
                            log.warning("attachment vision-describe failed: %s", _exc)
                        _n = len(_imgs)
                        _label = "an image" if _n == 1 else f"{_n} images"
                        if _desc:
                            _note = f"[The user attached {_label}. Description:]\n{_desc}"
                        else:
                            _note = f"[The user attached {_label}; automatic analysis was unavailable.]"
                        # When materialize already wrote the bytes, say so in
                        # the same note the model sees — otherwise it calls
                        # route_attachment, gets a ledger miss, and tells the
                        # user the image was "not filed" while it sits in the
                        # project inbox (live 2026-10-10).
                        _filed_rows = _provenance.get("filed_attachments") or []
                        if _filed_rows:
                            _bits = []
                            for _f in _filed_rows:
                                if not isinstance(_f, dict):
                                    continue
                                _where = _f.get("logical_path") or "?"
                                _dest = _f.get("destination") or ""
                                _tlab = _f.get("target_label") or _f.get("target") or ""
                                _bits.append(
                                    f"{_where} as {_dest}"
                                    + (f" for {_tlab}" if _tlab else "")
                                )
                            if _bits:
                                _note = (
                                    _note
                                    + "\n[Attachment ALREADY FILED on disk: "
                                    + "; ".join(_bits)
                                    + ". Do NOT tell the user it was not filed. "
                                    + "Only call route_attachment(when=\"last\") "
                                    + "if they want a DIFFERENT destination.]"
                                )
                        # Persist the note: the chat model's copy of this turn
                        # is replayed from the STORED row (see module header),
                        # so provenance is the only channel that reaches it.
                        _provenance["attachments_note"] = _note
                        user_message = (f"{_clean}\n\n{_note}" if _clean else _note).strip()
                        # chat_stream treats "" as "use user_message", so an
                        # image-only turn needs a truthy placeholder to persist.
                        _store_message = _clean if _clean else " "
                # P4.7 follow-up (2026-05-17) — chunk batching state. Buffer
                # accumulates deltas; flush triggers on (a) time window
                # elapsed, (b) char ceiling hit, (c) done=True, or (d) a
                # tool_status event arrives (must preserve order: any
                # pending deltas flush BEFORE the event). Tracks the timer
                # AFTER first append so the first chunk lands as fast as
                # the LLM produces it (no artificial first-chunk delay).
                _buffer: list[str] = []
                # Full reply accumulator — the chunk buffer is cleared on
                # every flush, so we keep a separate running copy to hand
                # to the unified mirror after the turn completes.
                _full_reply_parts: list[str] = []
                # Detach seam (2026-07-14): every frame the stream loop
                # emits goes through this sink so a client disconnect can
                # flip it to no-op WITHOUT cancelling generation.
                _sink = _SocketSink(websocket)

                # Stop-button support (2026-07-06): consume the stream inside
                # a task so the receive loop can CONCURRENTLY read a client
                # {"type":"stop"} frame and cancel the turn. Without this the
                # handler is blocked inside the async-for and a stop frame
                # sits unread until the turn ends on its own. Cancelling is
                # safe — chat_stream's finally runs end_turn and its persists
                # are asyncio.shield-protected, so the partial reply survives.
                _stopped = False
                _stopped_mid: str | None = None
                # The UI may send its next turn immediately after done=true,
                # while chat_stream is still closing its async generator.
                # Keep one follow-up frame so the receive loop cannot eat it.
                terminal_sent = [False]

                if _addressed_original is not None and _store_message is None:
                    _store_message = _addressed_original

                async def _run_stream(
                    user_message: str = user_message,
                    _voice_suffix: str = _voice_suffix,
                    _provenance: dict = _provenance,
                    is_regenerate: bool = is_regenerate,
                    _model_override: str | None = _model_override,
                    _store_message: str | None = _store_message,
                    _buffer: list[str] = _buffer,
                    _full_reply_parts: list[str] = _full_reply_parts,
                    _branch_group_id: str | None = _branch_group_id,
                    _sink: _SocketSink = _sink,
                    _turn_agent: str | None = _turn_agent,
                    _turn_agent_name: str = _turn_agent_name,
                    _quick_reply: bool = _quick_reply,
                    _terminal_sent: list[bool] = terminal_sent,
                ) -> None:
                    _buffer_started_at: float = 0.0
                    if _turn_agent:
                        # Tell the UI which bot is answering BEFORE the first
                        # delta so the bubble carries its badge while streaming.
                        await _sink.send_json({
                            "type": "agent",
                            "agent_key": _turn_agent,
                            "agent_name": _turn_agent_name,
                        })
                    async for chunk in agent.chat_stream(
                        conversation_id, user_message,
                        system_suffix=_voice_suffix,
                        provenance=_provenance,
                        skip_user_add=is_regenerate,
                        model_override=_model_override,
                        store_message=_store_message,
                        branch_group_id=_branch_group_id,
                        agent_key=_turn_agent,
                        quick_reply=_quick_reply,
                    ):
                        # P4.7 (2026-05-19) — correlation_id event. The agent
                        # emits this as the first chunk of every turn so the UI
                        # can match this assistant message to activity events
                        # fired by tools running inside the same correlation
                        # scope. Event-shaped (empty delta), pre-empts the
                        # buffer.  Older clients that don't read the field
                        # see byte-identical pre-P4.7 behavior — the empty-
                        # delta chunk produces no visible side effect on the
                        # delta-append path.
                        _chunk_corr_id = getattr(chunk, "correlation_id", "") or ""
                        if _chunk_corr_id:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({
                                "type": "correlation_id",
                                "correlation_id": _chunk_corr_id,
                            })

                        # Confirmation gate (2026-08-04) — a gated tool call
                        # emits an event-shaped chunk carrying the pending
                        # ask; forward it as its own frame so the chat UI
                        # renders the inline Approve/Decline bar. Same
                        # flush-first + empty-delta contract as
                        # correlation_id above; older clients ignore it.
                        _conf_req = getattr(chunk, "confirmation_request", None)
                        if _conf_req:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({
                                "type": "confirmation_request",
                                "contract_action": _conf_req.get("contract_action", ""),
                                "tool": _conf_req.get("tool_name", ""),
                                "summary": _conf_req.get("summary", ""),
                                "reason": _conf_req.get("reason", ""),
                            })
                        # Bots A2 (2026-09-02) — connect card: a tool refused because
                        # its integration is not connected. Cause + remedies were
                        # annotated server-side through the one remediation catalog.
                        _connect_req = getattr(chunk, "connect_request", None)
                        if _connect_req:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({
                                "type": "connect_request",
                                "integration": _connect_req.get("integration", ""),
                                "tool": _connect_req.get("tool_name", ""),
                                "settings_anchor": _connect_req.get("settings_anchor", ""),
                                "cause": _connect_req.get("cause", ""),
                                "remedies": _connect_req.get("remedies", []),
                            })
                        # Bots A3 — a routine DRAFT for the user to decide on.
                        _draft_req = getattr(chunk, "routine_draft", None)
                        if _draft_req:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({"type": "routine_draft", "draft": _draft_req})
                        # Bots B1 — a command's output for the dock.
                        _cmd_res = getattr(chunk, "command_result", None)
                        if _cmd_res:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({"type": "command_result", "result": _cmd_res})
                        # Bots B2 — the browser screen a read just used, for the dock.
                        _scr = getattr(chunk, "browser_screen", None)
                        if _scr:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({"type": "browser_screen", "screen": _scr})
                        # 2026-09-10 — a created deck, for the dock's canvas.
                        _deck = getattr(chunk, "deck_preview", None)
                        if _deck:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({"type": "deck_preview", "deck": _deck})

                        # Send tool status events for visibility. Event-shaped,
                        # not stream-shaped — flush any pending deltas FIRST so
                        # the UI sees them before the tool indicator.
                        if hasattr(chunk, "tool_name") and chunk.tool_name:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({
                                "type": "tool_status",
                                "tool": chunk.tool_name,
                                "status": chunk.tool_status or "running",
                            })

                        # P4.5 — speculative streaming retract. Event-shaped:
                        # flush any pending deltas FIRST so the client retracts
                        # against what it actually has on screen, not against
                        # an out-of-date snapshot. Then emit the retract event.
                        # If the chunk ALSO carries a delta (real replacement
                        # text), append it after the retract has been sent.
                        _replace_after = getattr(chunk, "replace_after", None)
                        if _replace_after:
                            if _buffer:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0
                            await _sink.send_json({
                                "type": "chunk",
                                "delta": "",
                                "replace_after": int(_replace_after),
                                "done": False,
                            })

                        if chunk.delta:
                            if not _buffer:
                                _buffer_started_at = time.monotonic()
                            _buffer.append(chunk.delta)
                            _full_reply_parts.append(chunk.delta)

                        # Flush triggers — done flushes immediately + carries
                        # the done flag. Otherwise flush when buffer hits the
                        # char ceiling or the time window elapsed. Pass the
                        # model id from the LLM response (when present) on
                        # the final frame so the UI can render the per-
                        # message chip without a refetch.
                        if chunk.done:
                            _model = ""
                            if chunk.response is not None and getattr(chunk.response, "model", None):
                                _model = chunk.response.model
                            await _flush_chunk_buffer(
                                _sink, _buffer, done=True, model=_model,
                            )
                            _terminal_sent[0] = True
                            _buffer_started_at = 0.0
                        elif _buffer:
                            elapsed = time.monotonic() - _buffer_started_at
                            total_chars = sum(len(d) for d in _buffer)
                            if total_chars >= _CHUNK_BATCH_MAX_CHARS or elapsed >= _CHUNK_BATCH_INTERVAL_SECONDS:
                                await _flush_chunk_buffer(_sink, _buffer, done=False)
                                _buffer_started_at = 0.0

                # Detached-turn completion (2026-07-14). Runs when a turn
                # whose client went away finishes in the background:
                # (a) nudge any RECONNECTED socket for this conversation so
                #     the UI reloads the persisted reply immediately,
                # (b) auto-title (persists via memory; a live socket learns
                #     the new title from the reload it just did),
                # (c) unified mirror — a channel-linked thread still gets
                #     the reply delivered to its channel.
                # Every step is fail-soft; the persisted rows written by
                # chat_stream are the durable truth regardless.
                async def _finish_detached_turn(
                    user_message: str = user_message,
                    is_regenerate: bool = is_regenerate,
                    _voice: bool = _voice,
                    _full_reply_parts: list[str] = _full_reply_parts,
                ) -> None:
                    _cs = getattr(websocket.app.state, "chat_sockets", None)
                    if _cs is not None:
                        with contextlib.suppress(Exception):
                            await _cs.push(conversation_id, {
                                "type": "background_result",
                                "conversation_id": conversation_id,
                            })
                    with contextlib.suppress(Exception):
                        await memory.auto_title(conversation_id, llm=agent._llm)
                    _svc = getattr(websocket.app.state, "mirror_service", None)
                    if _svc is not None and not _voice:
                        with contextlib.suppress(Exception):
                            await _svc.deliver_web_turn(
                                conversation_id=conversation_id,
                                user_text=user_message,
                                assistant_text="".join(_full_reply_parts),
                                echo_own_message=not is_regenerate,
                            )

                def _on_detached_turn_done(
                    task: asyncio.Task,
                    _finish=_finish_detached_turn,
                ) -> None:
                    _DETACHED_TURN_TASKS.discard(task)
                    if task.cancelled():
                        return
                    exc = task.exception()
                    if exc is not None:
                        # chat_stream handles LLM failures internally (it
                        # persists an error reply), so anything landing here
                        # is unexpected — log it, the persisted sentinel is
                        # the user-visible fallback.
                        log.warning(
                            "Detached chat turn errored: conversation=%s error=%r",
                            conversation_id, exc,
                        )
                    else:
                        log.info(
                            "Detached chat turn completed: conversation=%s",
                            conversation_id,
                        )
                    _t = asyncio.create_task(_finish())
                    _DETACHED_TURN_TASKS.add(_t)
                    _t.add_done_callback(_DETACHED_TURN_TASKS.discard)

                # Register the turn HERE, on accept — not inside
                # chat_stream, which only calls start_turn after its
                # preamble (identity hot-reload, prompt compose, skill
                # activation, history fetch). Until this landed, the
                # status endpoint answered {"phase": "idle"} for that
                # whole preamble — measured at ~14s on a loaded event
                # loop — and the UI's stale-turn reconciler reads `idle`
                # as "finished, and we missed the delivery". It then
                # force-cleared a turn that had not yet STARTED, which
                # closes the chat store's late-delta liveness gate: every
                # chunk of the real reply was dropped on arrival and the
                # answer was invisible until a manual browser reload
                # (2026-08-05 incident). Fail-soft — a broken registry
                # must never cost the user their turn.
                try:
                    _reg0 = getattr(websocket.app.state, "turn_registry", None)
                    if _reg0 is not None:
                        _reg0.accept_turn(conversation_id)
                except Exception:
                    log.debug("TurnRegistry.accept_turn failed", exc_info=True)

                _stream_task = asyncio.create_task(_run_stream())
                while not _stream_task.done():
                    _recv_task = asyncio.create_task(websocket.receive_text())
                    _done_set, _ = await asyncio.wait(
                        {_stream_task, _recv_task},
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    if _recv_task not in _done_set:
                        # Stream finished on its own — drop the pending receive.
                        _recv_task.cancel()
                        with contextlib.suppress(asyncio.CancelledError, Exception):
                            await _recv_task
                        break
                    # A client frame arrived while the turn was streaming.
                    try:
                        _raw2 = _recv_task.result()
                    except WebSocketDisconnect:
                        # Client went away mid-turn (SPA navigation, page
                        # reload, network drop). Do NOT cancel the turn —
                        # DETACH it: mute the sink, keep a strong ref, and
                        # let generation run to completion in the background.
                        # chat_stream persists the reply + closes the
                        # TurnRegistry entry; the reconnect path (in_flight
                        # hello + background_result push + loadMessages)
                        # surfaces it. Cancelling here was the root cause of
                        # the 2026-07-14 "reply did not complete" incident.
                        _sink.detached = True
                        log.info(
                            "Client disconnected mid-turn — detaching turn "
                            "for conversation=%s (generation continues)",
                            conversation_id,
                        )
                        _DETACHED_TURN_TASKS.add(_stream_task)
                        _stream_task.add_done_callback(_on_detached_turn_done)
                        raise
                    except Exception:
                        _raw2 = ""
                    try:
                        _ctrl = json.loads(_raw2) if _raw2 else {}
                    except Exception:
                        _ctrl = {}
                    _ctype = _ctrl.get("type") if isinstance(_ctrl, dict) else None
                    if _ctype == "stop":
                        if terminal_sent[0]:
                            # A late stop applies to the queued follow-up,
                            # not the already delivered completed answer.
                            pending_raw = None
                            continue
                        _stopped = True
                        pending_raw = None
                        # Capture the draft row id BEFORE the agent's finally
                        # clears the registry, so we can finalize the partial.
                        try:
                            _reg = getattr(websocket.app.state, "turn_registry", None)
                            _st = _reg.get_status(conversation_id) if _reg else None
                            _stopped_mid = _st.message_id if _st else None
                        except Exception:
                            _stopped_mid = None
                        _stream_task.cancel()
                        break
                    if _ctype == "ping":
                        with contextlib.suppress(Exception):
                            await websocket.send_json({"type": "pong"})
                    elif pending_raw is None:
                        pending_raw = _raw2
                    else:
                        await websocket.send_json({
                            "type": "error",
                            "code": "turn_queue_full",
                            "message": "One follow-up message is already waiting.",
                            "recoverable": True,
                        })

                _cancelled = False
                try:
                    await _stream_task
                except asyncio.CancelledError:
                    _cancelled = True

                if _cancelled:
                    # User stop. Finalize the partial draft row (best-effort)
                    # so a later reload doesn't show a stuck streaming cursor;
                    # boot-time orphan cleanup is the backstop.
                    if _stopped_mid:
                        with contextlib.suppress(Exception):
                            await memory.upsert_assistant_message(
                                conversation_id, "".join(_full_reply_parts),
                                message_id=_stopped_mid, streaming=False,
                            )
                    with contextlib.suppress(Exception):
                        _reg = getattr(websocket.app.state, "turn_registry", None)
                        if _reg is not None:
                            _reg.set_phase(conversation_id, "cancelled")
                    # Terminal frame so the UI finalizes the partial reply and
                    # re-enables the composer (the async-for was cancelled
                    # before it could emit its own done=true frame).
                    with contextlib.suppress(Exception):
                        await _flush_chunk_buffer(
                            _sink, _buffer, done=True, stopped=True,
                        )
                    # Skip auto-title / mirror on a user-stopped turn.
                    continue

                # After streaming completes, auto-title in the background
                # so it never blocks the handler from processing the next
                # user message (was causing "infinite thinking" on the
                # second message in a conversation).

                async def _auto_title() -> None:
                    try:
                        new_title = await memory.auto_title(
                            conversation_id, llm=agent._llm,
                        )
                        if new_title:
                            await websocket.send_json({
                                "type": "title",
                                "title": new_title,
                            })
                    except Exception:
                        log.debug("Auto-title failed", exc_info=True)

                asyncio.create_task(_auto_title())

                # Unified conversation mirror (2026-07-06) — deliver this
                # web-composed turn OUT to its originating channel when the
                # conversation is a channel-linked owner thread
                # (channel-<name>-<chat_id>). This is the direction that
                # was entirely missing: before, typing in the web view of a
                # Telegram thread saved the reply to the DB but never sent
                # it to the phone. Fully fail-soft + fire-and-forget so a
                # send failure can never affect the user's web reply.
                mirror_service = getattr(websocket.app.state, "mirror_service", None)
                if mirror_service is not None and not _voice:
                    _full_reply = "".join(_full_reply_parts)

                    # Loop variables bound as defaults (B023) — the task is
                    # created in this same iteration, but binding makes the
                    # capture explicit and future-proof. Owner decision D4
                    # (2026-07-06): echo the owner's own message too — but
                    # not on a regenerate (the user didn't re-type it).
                    async def _mirror_out(
                        _svc: object = mirror_service,
                        _cid: str = conversation_id,
                        _user: str = user_message,
                        _reply: str = _full_reply,
                        _echo: bool = not is_regenerate,
                    ) -> None:
                        try:
                            await _svc.deliver_web_turn(
                                conversation_id=_cid,
                                user_text=_user,
                                assistant_text=_reply,
                                echo_own_message=_echo,
                            )
                        except Exception:
                            log.debug("unified mirror deliver_web_turn failed", exc_info=True)

                    asyncio.create_task(_mirror_out())
            except WebSocketDisconnect:
                # Client disconnected mid-turn — propagate to the outer
                # handler (never try to send an error frame on a dead socket).
                raise
            except Exception as exc:
                from agntspace.infra.cost_tracker import BudgetExceededError
                from agntspace.llm.base import LLMError

                if isinstance(exc, BudgetExceededError):
                    log.warning("Budget exceeded during chat: %s", exc)
                    detail = f"⚠ {exc}"
                elif isinstance(exc, LLMError):
                    log.error("LLM error during chat: %s", exc.user_message)
                    detail = exc.user_message
                else:
                    log.exception("Error during streaming response")
                    detail = str(exc)
                    if len(detail) > 300:
                        detail = detail[:300] + "…"
                # The turn is over. chat_stream's own finally normally does
                # this, but a failure raised OUTSIDE it (message prep, task
                # creation) would otherwise leave the accept_turn entry
                # behind and the conversation would read as busy forever.
                # end_turn is documented as a safe no-op when already gone.
                with contextlib.suppress(Exception):
                    _rege = getattr(websocket.app.state, "turn_registry", None)
                    if _rege is not None:
                        _rege.end_turn(conversation_id)
                await websocket.send_json({
                    "type": "error",
                    "message": detail or "Internal error during response generation",
                })
    except WebSocketDisconnect:
        log.info("WebSocket disconnected: conversation=%s", conversation_id)
    finally:
        if chat_sockets is not None:
            chat_sockets.unregister(conversation_id, websocket)
