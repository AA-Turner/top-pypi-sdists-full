"""Telegram channel — Bot API with long-polling or webhook.

When no webhook URL is provided, the channel starts a background polling
loop (``getUpdates`` with 30s long-poll timeout) so it works behind NAT
and firewalls with zero setup.  When a webhook URL IS provided, polling
is skipped and the server receives pushes from Telegram instead.

Photos sent to the bot are intercepted before the chat agent: the
highest-resolution copy is downloaded via the Bot API ``getFile`` +
``file/bot<TOKEN>/<file_path>`` endpoints, saved into the inbox of
whichever destination the attachment is FOR, and handed to that
destination's pipeline. The reply that goes back into the same Telegram
thread reports what actually happened. The chat agent never sees the
photo bytes — that path is for text + caption-bearing messages.

**Where an attachment goes is a decision, not a constant.** Until
2026-08-09 this module routed every photo to ``ReceiptIngest``
unconditionally, which made "the next picture is for the boat project,
not a receipt" an instruction nothing could honour — the agent would say
"Locked", the photo would go to finance anyway, and the user would be
told their lock photo was an unreadable receipt. The destination now
comes from :class:`~agntspace.channels.attachment_routing.AttachmentRouter`:
an explicit chat directive first, then the attachment's own caption, then
the configured default (``finance`` — so the canonical "drop a receipt in
Telegram → see a draft at /finance" flow is unchanged).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

from agntspace.channels.base import Channel, ChannelMessage
from agntspace.vault.attachment_preview import mirrored_attachment

if TYPE_CHECKING:
    from agntspace.channels.attachment_intent import (
        AttachmentIntentClassifier,
        IntentVerdict,
    )
    from agntspace.channels.attachment_routing import AttachmentRouter, RoutingDirective
    from agntspace.finance.ingest import IngestResult, ReceiptIngest
    from agntspace.memory.conversation import ConversationMemory
    from agntspace.vault.paths import VaultPaths

log = logging.getLogger(__name__)

_MAX_MSG_LEN = 4096
# Bot API sendDocument limit: https://core.telegram.org/bots/api#senddocument
MAX_DOCUMENT_BYTES = 50_000_000
_POLL_TIMEOUT = 30  # Telegram long-poll timeout (seconds)
_FILE_DOWNLOAD_TIMEOUT = 30  # seconds — Telegram file fetch
_MAX_PHOTO_BYTES = 15 * 1024 * 1024  # 15 MB cap; mirrors receipt-image file-type spec

# Document (file-attachment) receipts (2026-08-04). Telegram recompresses
# anything sent as a PHOTO — server-side, typically to ~1280px on the long
# side — which is precisely the information loss that makes a long receipt
# unreadable. Sending the same receipt as a FILE preserves the original
# pixels. Before this branch existed a receipt sent as a file fell through to
# the chat agent and never reached the finance pipeline at all.
_RECEIPT_DOC_EXTS = frozenset({  # arch:deterministic — mirrors finance _IMAGE_EXTS + _PDF_EXTS
    ".jpg", ".jpeg", ".png", ".heic", ".webp", ".pdf",
})
_RECEIPT_DOC_MIME_EXT = {  # arch:deterministic — MIME → extension for the same closed set
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/heic": ".heic",
    "image/heif": ".heic",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

# Short timeout for the dormant probe — we don't want a 30s long-poll
# while we're already in conflict; just check if we can reclaim the bot.
_DORMANT_PROBE_TIMEOUT = 5.0


class TelegramChannel(Channel):
    """Telegram Bot API channel with automatic polling fallback.

    The cooperative-conflict state machine (consecutive-409 tracking,
    DORMANT transition, recovery probe, ActivityLogger emission) lives
    on the ``Channel`` base class. This class only provides the
    Telegram-specific bits: classify a 409 as a conflict signal, run
    one short ``getUpdates`` as the recovery probe.
    """

    name = "telegram"

    # Telegram's 409 is unambiguous — three consecutive ones reliably
    # mean another instance owns the bot. Inherits base class
    # _DORMANT_PROBE_INTERVAL of 5 min, no need to override.
    _CONFLICT_THRESHOLD = 3  # arch:deterministic — Telegram 409 conflict count before dormancy; structural reliability, not user strategy

    def __init__(self, bot_token: str, webhook_url: str = "", mode: str = "personal") -> None:
        super().__init__()  # initializes the base-class health state
        self._token = bot_token
        self._webhook_url = webhook_url
        # Personal vs dedicated, mirroring WhatsApp (channels/whatsapp.py).
        # "personal" (default) = the owner's own bot: their DMs ARE the
        # owner talking to their agent, so they are self/trusted and must
        # NOT be wrapped in the untrusted-content envelope. Without this
        # tag, classify_is_self() fell through to is_self=False and every
        # owner message got sanitized as UNTRUSTED CHANNEL CONTENT — the
        # model then narrated the wrapper ("The untrusted block contains
        # only: 'Test'") instead of replying. "dedicated" (future) would
        # answer third parties on the owner's behalf → untrusted.
        self._mode = mode
        self._base_url = f"https://api.telegram.org/bot{bot_token}"
        self._file_url_base = f"https://api.telegram.org/file/bot{bot_token}"
        self._connected = False
        self._message_callback: Callable | None = None
        self._chat_id: str | None = None
        self._bot_username: str | None = None
        self._bot_name: str | None = None
        self._poll_task: asyncio.Task | None = None
        self._poll_offset: int = 0
        # Optional injected services — main.py wires these post-init so
        # photo-bearing messages can route directly to the finance pipeline.
        # When either is None, photos fall through to the chat agent (or
        # are dropped if there's no caption).
        self._receipt_ingest: ReceiptIngest | None = None
        self._vault_paths: VaultPaths | None = None
        # Conversation memory — when wired, the photo intercept also writes
        # user + assistant turns to ``channel-telegram-<chat_id>`` so the
        # AgntSpace web chat mirrors the Telegram thread (image inline +
        # bot reply). Without this, the photo intercept still works but
        # the web chat shows nothing.
        self._conversation_memory: ConversationMemory | None = None
        # Attachment routing (2026-08-09). When None, every attachment takes
        # the finance route — i.e. exactly the pre-routing behaviour, so an
        # unwired router degrades to the old default instead of dropping
        # photos. The project/KB services back "which project?" name
        # resolution; without them a routed attachment still lands, in the
        # destination's fallback inbox rather than under a guessed target.
        self._attachment_router: AttachmentRouter | None = None
        # Zero-arg provider returning {destination: [{"slug", "title"}, …]}.
        # A CALLABLE, not the services themselves: the KB service is built
        # far later in the boot sequence than this wiring runs, and a lazy
        # read off app.state removes the ordering constraint entirely (a
        # second wire_finance call site is the kind of drift that leaves one
        # of them permanently unwired).
        self._routing_candidates: Callable[[], dict[str, list[dict]]] | None = None
        # The intent tier (2026-08-16) — the LLM classifier that READS the
        # image and the caption when no deterministic rule matched. When
        # None the tier is SKIPPED, never faked: routing degrades to exactly
        # the three-tier deterministic chain that shipped 2026-08-09.
        self._intent_classifier: AttachmentIntentClassifier | None = None
        # Vault handles for the `open_loop` destination's delivery path (the
        # open-loops ledger). Without them that destination has nowhere to
        # deliver, so it is removed from the classifier's allowed set rather
        # than routed into a dead end (Rule 26).
        self._vault_reader: Any = None
        self._vault_writer: Any = None
        self._root_dir: str = ""
        # Set by ``wire_finance`` (even when finance itself is absent and it
        # wires ``None``): the poll loop holds until the attachment path has
        # been decided, so a photo is never pulled before it can be routed.
        self._attachments_wired = False

    # ------------------------------------------------------------------
    # Dependency wiring
    # ------------------------------------------------------------------

    def wire_finance(
        self,
        *,
        receipt_ingest: ReceiptIngest | None,
        vault_paths: VaultPaths | None,
        conversation_memory: ConversationMemory | None = None,
        activity: Any = None,
        attachment_router: AttachmentRouter | None = None,
        routing_candidates: Callable[[], dict[str, list[dict]]] | None = None,
        intent_classifier: AttachmentIntentClassifier | None = None,
        vault_reader: Any = None,
        vault_writer: Any = None,
        root_dir: str = "",
    ) -> None:
        """Attach the finance receipt pipeline to this channel.

        Called at boot (``main.py``) AND from the connect endpoint
        (``api/routes/channels.py``) so a channel created or refreshed
        through the Settings UI gets the SAME wiring the boot path provides.
        Without this, a UI-connected/reconnected Telegram channel runs with
        ``_receipt_ingest is None`` and silently drops receipt photos: they
        fall through to the chat agent, and a caption-less photo is dropped
        entirely at ``handle_webhook`` (no draft, no ``finance/inbox`` file,
        no error). The boot-only wiring was the sole assignment site, so any
        connect/reconnect through the UI produced this dead channel.

        Idempotent — safe to call repeatedly. Every argument after
        ``vault_paths`` is only overwritten when a non-None value is
        supplied, so a later partial call cannot clear an earlier wiring.
        """
        self._receipt_ingest = receipt_ingest
        self._vault_paths = vault_paths
        if conversation_memory is not None:
            self._conversation_memory = conversation_memory
        if activity is not None:
            self._activity = activity
        if attachment_router is not None:
            self._attachment_router = attachment_router
        if routing_candidates is not None:
            self._routing_candidates = routing_candidates
        if intent_classifier is not None:
            self._intent_classifier = intent_classifier
        if vault_reader is not None:
            self._vault_reader = vault_reader
        if vault_writer is not None:
            self._vault_writer = vault_writer
        if root_dir:
            self._root_dir = root_dir
        self._attachments_wired = True

    def _dispatch_requirements(self) -> dict[str, bool]:
        """Button presses and attachments are dispatched by this class
        itself, not through the message handler, so each is a requirement
        of its own: a press pulled before its handler is attached is
        acknowledged and lost, and so is a photo pulled before
        ``wire_finance``."""
        reqs = super()._dispatch_requirements()
        reqs["button_handler"] = getattr(self, "_callback_handler", None) is not None
        reqs["attachment_pipeline"] = self._attachments_wired
        return reqs

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def connect(self) -> None:
        """Validate bot token, set webhook or start polling."""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{self._base_url}/getMe")
            data = resp.json()
            if not data.get("ok"):
                raise ConnectionError(f"Telegram bot token invalid: {data}")

            bot_info = data["result"]
            self._bot_username = bot_info.get("username")
            self._bot_name = bot_info.get("first_name")
            log.info("Telegram connected: @%s", self._bot_username)

            if self._webhook_url:
                # Webhook mode — Telegram pushes to us
                wh_resp = await client.post(
                    f"{self._base_url}/setWebhook",
                    json={"url": self._webhook_url},
                )
                wh_data = wh_resp.json()
                if not wh_data.get("ok"):
                    log.warning("Telegram webhook set failed: %s", wh_data)
                else:
                    log.info("Telegram webhook set: %s", self._webhook_url)
            else:
                # Polling mode — we pull from Telegram
                # Clear any stale webhook first
                await client.post(f"{self._base_url}/deleteWebhook")
                log.info("Telegram polling mode — no webhook, starting getUpdates loop")

        self._connected = True
        self._mark_active()  # base class — health=ACTIVE, conflict counter=0

        # Start polling if no webhook
        if not self._webhook_url:
            self._poll_task = asyncio.create_task(self._poll_loop())

    async def disconnect(self) -> None:
        """Stop polling, remove webhook, mark disconnected."""
        # Stop polling first
        if self._poll_task and not self._poll_task.done():
            self._poll_task.cancel()
            try:
                await self._poll_task
            except (asyncio.CancelledError, Exception):
                pass
            self._poll_task = None

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(f"{self._base_url}/deleteWebhook")
        except Exception:
            log.debug("Telegram deleteWebhook failed (ignoring)", exc_info=True)

        self._connected = False
        self._bot_username = None
        self._bot_name = None
        self._mark_disconnected()  # base class — health=DISCONNECTED
        log.info("Telegram disconnected")

    @property
    def is_connected(self) -> bool:
        return self._connected

    def get_info(self) -> dict[str, Any]:
        """Return bot metadata for status endpoints."""
        return {
            "bot_username": self._bot_username,
            "bot_name": self._bot_name,
            "webhook_url": self._webhook_url or None,
            "chat_id": self._chat_id,
            "mode": "webhook" if self._webhook_url else "polling",
        }

    # ------------------------------------------------------------------
    # Polling loop
    # ------------------------------------------------------------------

    async def _poll_loop(self) -> None:
        """Background loop: long-poll getUpdates and dispatch messages.

        Telegram's ``getUpdates`` returns HTTP 200 with
        ``{"ok": false, "error_code": 409, ...}`` when a SECOND instance
        polls the same bot token. We classify that as a conflict signal
        and hand it to the base class's cooperative-shutdown machinery
        (``_record_conflict``). After ``_CONFLICT_THRESHOLD`` consecutive
        409s the channel transitions to DORMANT; this loop notices via
        ``self.is_dormant`` and runs ``_run_dormant_probe_cycle()`` (also
        on the base class) instead of the normal long-poll.

        Recovery is automatic — when the probe (``_attempt_dormant_probe``
        below) successfully reclaims the bot, the base class transitions
        back to ACTIVE and we resume normal polling.

        See ``channels/base.py`` for the full state-machine and the
        2026-04-25 / 2026-04-26 architectural reasoning behind it.
        """
        log.debug("Telegram poll loop started (offset=%d)", self._poll_offset)
        while self._connected:
            try:
                # Pull nothing until the handlers are attached: Telegram
                # keeps undelivered updates for 24 h, but once an offset
                # moves past one it is gone, and at boot the backlog of
                # everything sent while the server was down is fetched in
                # the first poll, ~30 s before main.py wires the channel.
                # The dormant probe needs no gate of its own: dormancy is
                # only reached after this loop has polled, i.e. once ready.
                if not self.dispatch_ready:
                    await self.wait_until_dispatch_ready()
                    continue

                if self.is_dormant:
                    await self._run_dormant_probe_cycle()
                    continue

                async with httpx.AsyncClient(timeout=_POLL_TIMEOUT + 10) as client:
                    resp = await client.get(
                        f"{self._base_url}/getUpdates",
                        params={
                            "offset": self._poll_offset,
                            "timeout": _POLL_TIMEOUT,
                            "allowed_updates": '["message","callback_query"]',
                        },
                    )
                    data = resp.json()
                    if not data.get("ok"):
                        if data.get("error_code") == 409:
                            # Hand off to the base-class state machine.
                            self._record_conflict("telegram_409", {
                                "description": data.get("description", ""),
                                "bot_username": self._bot_username or "",
                            })
                            await asyncio.sleep(5)
                            continue
                        # Some other API error — log and back off, but
                        # don't count it toward the conflict threshold.
                        log.warning("Telegram getUpdates error: %s", data)
                        await asyncio.sleep(5)
                        continue

                    # Successful response — base class clears the
                    # consecutive-conflict counter.
                    self._mark_active()

                    for update in data.get("result", []):
                        self._poll_offset = update["update_id"] + 1
                        # Dispatch via the same handler as webhook
                        try:
                            await self.handle_webhook(update)
                        except Exception:
                            log.exception("Telegram poll handler error")

            except asyncio.CancelledError:
                break
            except Exception:
                log.debug("Telegram poll error, retrying in 5s", exc_info=True)
                await asyncio.sleep(5)

        log.debug("Telegram poll loop stopped")

    async def _attempt_dormant_probe(self) -> bool:
        """One short ``getUpdates`` probe to test bot ownership.

        Called by the base class's ``_run_dormant_probe_cycle()`` after
        the probe-interval sleep. Returns True iff we reclaimed the bot
        (in which case the base class transitions us back to ACTIVE);
        False to stay dormant.

        On reclaim, also drains whatever updates the probe returned so
        the next poll-loop iteration doesn't re-fetch stale offsets.
        """
        try:
            async with httpx.AsyncClient(timeout=_DORMANT_PROBE_TIMEOUT) as client:
                resp = await client.get(
                    f"{self._base_url}/getUpdates",
                    params={
                        # timeout=0 => non-blocking probe
                        "offset": self._poll_offset,
                        "timeout": 0,
                        "allowed_updates": '["message","callback_query"]',
                    },
                )
                data = resp.json()
        except Exception:
            log.debug("Telegram dormant probe failed (network/timeout)", exc_info=True)
            return False

        if data.get("ok"):
            # Drain whatever the probe returned so we don't lose messages.
            for update in data.get("result", []):
                self._poll_offset = update["update_id"] + 1
                try:
                    await self.handle_webhook(update)
                except Exception:
                    log.exception("Telegram dormant-probe handler error")
            return True

        if data.get("error_code") == 409:
            log.debug("Telegram dormant probe: still in conflict")
        else:
            log.debug("Telegram dormant probe: non-409 error %s", data)
        return False

    # ------------------------------------------------------------------
    # Sending
    # ------------------------------------------------------------------

    async def send_message(self, chat_id: str, text: str, *, raise_on_error: bool = False) -> None:
        """Send a text message, splitting if it exceeds Telegram's 4096-char limit."""
        if not text:
            return
        chunks = _split_message(text)
        async with httpx.AsyncClient(timeout=15) as client:
            for chunk in chunks:
                try:
                    resp = await client.post(
                        f"{self._base_url}/sendMessage",
                        json={
                            "chat_id": chat_id,
                            "text": chunk,
                            "parse_mode": "Markdown",
                        },
                    )
                    data = resp.json()
                    # Markdown parse failure — retry as plain text
                    if not data.get("ok") and "parse" in str(data.get("description", "")).lower():
                        resp = await client.post(
                            f"{self._base_url}/sendMessage",
                            json={"chat_id": chat_id, "text": chunk},
                        )
                        data = resp.json()
                    if not resp.is_success or data.get("ok") is not True:
                        raise RuntimeError("Telegram rejected sendMessage")
                except Exception:
                    if raise_on_error:
                        raise
                    log.exception("Telegram send_message failed for chat %s", chat_id)

    async def send_document(self, chat_id: str, filename: str, content: bytes) -> None:
        """Upload one file and require a successful remote acknowledgement."""
        if not chat_id or not filename or not content or len(content) > MAX_DOCUMENT_BYTES:
            raise ValueError("Invalid Telegram document or document too large")
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                f"{self._base_url}/sendDocument",
                data={"chat_id": chat_id},
                files={"document": (filename, content, "application/octet-stream")},
            )
            if not response.is_success or response.json().get("ok") is not True:
                raise RuntimeError("Telegram rejected sendDocument")

    async def send_notification(self, chat_id: str, text: str) -> None:
        """Send a notification (bell-prefixed message)."""
        await self.send_message(chat_id, f"\U0001f514 {text}", raise_on_error=True)

    # ── Inline keyboards + callback queries (A2, 2026-09-02) ──────────

    def on_callback(self, handler) -> None:  # noqa: ANN001
        """Register the callback-query handler: ``async (data, *, chat_id,
        sender, sender_id) -> str | None`` (the returned text is shown as the
        button's acknowledgement)."""
        self._callback_handler = handler

    async def send_message_with_buttons(self, chat_id: str, text: str, buttons: list) -> str | None:
        """Send ``text`` with an inline keyboard (rows of ``{text, callback_data}``).
        Returns the sent message id (so the keyboard can be cleared once
        answered), or None when the send failed. Plain text — no Markdown
        parse mode, so a tool summary with underscores cannot break it."""
        if not text:
            return None
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    f"{self._base_url}/sendMessage",
                    json={"chat_id": chat_id, "text": text[:4000],
                          "reply_markup": {"inline_keyboard": buttons}},
                )
                data = resp.json()
            if data.get("ok"):
                return str((data.get("result") or {}).get("message_id", "")) or None
            log.warning("Telegram send_message_with_buttons refused: %s", data.get("description"))
        except Exception:
            log.exception("Telegram send_message_with_buttons failed for chat %s", chat_id)
        return None

    async def _answer_callback(self, callback_query_id: str, text: str) -> None:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(f"{self._base_url}/answerCallbackQuery",
                                  json={"callback_query_id": callback_query_id, "text": (text or "")[:190]})
        except Exception:
            log.debug("Telegram answerCallbackQuery failed", exc_info=True)

    async def _clear_keyboard(self, chat_id: str, message_id: str) -> None:
        """Remove the buttons from an answered ask so it cannot be pressed twice."""
        if not message_id:
            return
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(f"{self._base_url}/editMessageReplyMarkup",
                                  json={"chat_id": chat_id, "message_id": int(message_id),
                                        "reply_markup": {"inline_keyboard": []}})
        except Exception:
            log.debug("Telegram editMessageReplyMarkup failed", exc_info=True)

    async def _handle_callback_query(self, cq: dict) -> str | None:
        """A button press. Dispatches to the registered handler (the decision
        lives there, over the confirmation gate), acknowledges the press, and
        clears the keyboard. Nothing here decides anything itself."""
        data = str(cq.get("data") or "")
        message = cq.get("message") or {}
        chat_id = str((message.get("chat") or {}).get("id", ""))
        message_id = str(message.get("message_id", ""))
        frm = cq.get("from") or {}
        sender_first = frm.get("first_name", "User")
        sender_last = frm.get("last_name", "")
        sender = f"{sender_first} {sender_last}".strip() if sender_last else sender_first
        sender_id = str(frm.get("id", ""))
        handler = getattr(self, "_callback_handler", None)
        ack: str | None = None
        if handler is not None and data:
            try:
                ack = await handler(data, chat_id=chat_id, sender=sender, sender_id=sender_id)
            except Exception:
                log.exception("Telegram callback handler failed")
        await self._answer_callback(str(cq.get("id", "")), ack or "")
        if ack is not None and chat_id:
            await self._clear_keyboard(chat_id, message_id)
        return ack

    # ------------------------------------------------------------------
    # Receiving
    # ------------------------------------------------------------------

    async def handle_webhook(self, payload: dict[str, Any]) -> str | None:
        """Process an incoming Telegram update (from webhook or poll).

        Returns the response text that was sent back into the chat thread,
        or None if no response was produced.

        Routing:
          1. Photo + finance subsystem wired → run receipt pipeline,
             reply with draft summary, return without invoking the chat agent.
          2. Text (or photo+caption when finance is unwired) → forward
             to the chat agent via the registered ``_message_callback``.
        """
        # A2: an inline-keyboard press arrives as callback_query, not message.
        if payload.get("callback_query"):
            return await self._handle_callback_query(payload["callback_query"])
        message = payload.get("message", {})
        text = message.get("text", "") or message.get("caption", "")
        chat_id = str(message.get("chat", {}).get("id", ""))
        sender_first = message.get("from", {}).get("first_name", "User")
        sender_last = message.get("from", {}).get("last_name", "")
        sender = f"{sender_first} {sender_last}".strip() if sender_last else sender_first
        sender_id = str(message.get("from", {}).get("id", ""))
        photo = message.get("photo") or []
        document = message.get("document") or {}

        if not chat_id:
            return None

        self._chat_id = chat_id

        # ── Photo intercept: receipt pipeline ──
        # Run the finance pipeline when (a) a photo is attached and (b) the
        # finance services are wired. Reply with the draft summary directly
        # in the same chat thread; do NOT invoke the chat agent — the
        # finance pipeline IS the response for receipt-shaped messages.
        if photo:
            log.info(
                "Telegram photo received from chat=%s sender=%s sizes=%d (intercept_wired=%s)",
                chat_id,
                sender_id,
                len(photo),
                self._receipt_ingest is not None and self._vault_paths is not None,
            )
        if photo and self._receipt_ingest is not None and self._vault_paths is not None:
            try:
                reply = await self._handle_photo(
                    photo=photo,
                    sender_id=sender_id,
                    chat_id=chat_id,
                    caption=text,
                )
                if reply:
                    log.info("Telegram photo intercept replied (len=%d)", len(reply))
            except Exception:
                log.exception("Telegram photo intercept failed")
                reply = (
                    "I received a photo but couldn't process it. "
                    "Please try again or send the receipt to /finance manually."
                )
            if reply:
                await self.send_message(chat_id, reply)
            return reply

        # ── Document intercept: an UNCOMPRESSED receipt, or a routed file ──
        # Same pipeline as the photo branch, but the bytes are the user's
        # original file. Two ways an attachment is claimed: it is
        # receipt-shaped (the default route can use it), OR the user has
        # explicitly said where the next attachment goes — in which case a
        # .docx or .csv for a project must be honoured rather than dropped
        # into the chat agent, which cannot see the bytes at all.
        if (
            document
            and self._receipt_ingest is not None
            and self._vault_paths is not None
            and self._claimable_document_ext(document, chat_id) is not None
        ):
            try:
                reply = await self._handle_document(
                    document=document,
                    sender_id=sender_id,
                    chat_id=chat_id,
                    caption=text,
                )
                if reply:
                    log.info("Telegram document intercept replied (len=%d)", len(reply))
            except Exception:
                log.exception("Telegram document intercept failed")
                reply = (
                    "I received a file but couldn't process it. "
                    "Please try again or send the receipt to /finance manually."
                )
            if reply:
                await self.send_message(chat_id, reply)
            return reply

        # ── Text (and photos when finance not wired) flow to the chat agent ──
        if not text:
            if photo or document:
                # Never a silent drop: name which of the two reasons it was.
                wired = self._receipt_ingest is not None and self._vault_paths is not None
                log.warning(
                    "Telegram %s from chat=%s dropped: %s, and there is no caption "
                    "for the chat agent",
                    "photo" if photo else "document",
                    chat_id,
                    "this file type is not handled" if wired else "no receipt pipeline is wired",
                )
            return None

        # Owner-trust gate is PRIVATE-CHAT ONLY. A private 1:1 chat with a
        # personal bot is the owner (self/trusted). Group / supergroup /
        # channel messages come from OTHER people, so "personal" is applied
        # only when chat.type == "private" (or is absent, for backward-compat
        # with older payloads). This closes the hole where adding the bot to a
        # group would have trusted every member's messages. The DM pairing
        # gate still runs regardless (it keys off raw is_self/from_me, not
        # channel_mode), so a stranger DMing a personal bot is still gated.
        chat_type = message.get("chat", {}).get("type", "")
        resolved_mode = self._mode if chat_type in ("", "private") else ""

        channel_msg = ChannelMessage(
            channel="telegram",
            sender=sender,
            text=text,
            metadata={
                "chat_id": chat_id,
                "sender_id": sender_id,
                "message_id": str(message.get("message_id", "")),
                "chat_type": chat_type,
                "channel_mode": resolved_mode,
            },
        )

        if self._message_callback:
            response = await self._message_callback(channel_msg)
            if response:
                await self.send_message(chat_id, response)
            return response

        return None

    # ------------------------------------------------------------------
    # Photo intercept helpers (Phase 1.5 — finance receipt pipeline)
    # ------------------------------------------------------------------

    async def _handle_photo(
        self,
        *,
        photo: list[dict[str, Any]],
        sender_id: str,
        chat_id: str,
        caption: str,
    ) -> str | None:
        """Download the highest-resolution photo and deliver it to whichever
        destination the router says it is for. Never raises; any error
        becomes a graceful user-facing message.
        """
        if self._receipt_ingest is None or self._vault_paths is None:
            return None

        # Pick the highest-resolution variant — Telegram returns photos as
        # an array of resolutions, with the largest typically last but we
        # don't trust ordering.
        best = max(
            photo,
            key=lambda p: (p.get("width") or 0) * (p.get("height") or 0),
            default=None,
        )
        if not best:
            return None
        file_id = best.get("file_id")
        if not file_id:
            return None
        if (best.get("file_size") or 0) > _MAX_PHOTO_BYTES:
            return (
                "That image is too large to process as a receipt "
                f"(over {_MAX_PHOTO_BYTES // (1024 * 1024)} MB). "
                "Try cropping or compressing it first."
            )

        # Download bytes
        bytes_data = await self._download_telegram_file(file_id)
        if bytes_data is None:
            return "I couldn't download that image from Telegram. Please try again."

        return await self._deliver_attachment(
            data=bytes_data,
            ext=".jpg",
            sender_id=sender_id,
            chat_id=chat_id,
            caption=caption,
            inline_preview=True,
        )

    @staticmethod
    def _receipt_document_ext(document: dict[str, Any]) -> str | None:
        """The receipt extension for a Telegram ``document``, or ``None`` when
        the attachment isn't receipt-shaped (so it belongs to the chat agent).

        Filename extension wins — it is what the user actually sent, and
        Telegram's ``mime_type`` is client-supplied and frequently
        ``application/octet-stream`` for the same file. MIME is the fallback.
        """
        name = str(document.get("file_name") or "")
        if "." in name:
            ext = name[name.rfind("."):].lower()
            if ext in _RECEIPT_DOC_EXTS:
                return ext
        mime = str(document.get("mime_type") or "").split(";")[0].strip().lower()
        return _RECEIPT_DOC_MIME_EXT.get(mime)

    def _claimable_document_ext(
        self, document: dict[str, Any], chat_id: str,
    ) -> str | None:
        """The extension to save this document under, or ``None`` to leave it
        to the chat agent.

        Receipt-shaped documents are always claimed (unchanged). Anything
        else is claimed ONLY when a routing directive is standing for this
        conversation — the user has said where it goes, and the chat agent
        cannot receive file bytes, so refusing it would silently discard a
        file the user was told would be filed.

        Uses ``peek``, never ``consume``: the directive must survive to be
        consumed by ``_resolve_route`` during delivery.
        """
        receipt_ext = self._receipt_document_ext(document)
        if receipt_ext is not None:
            return receipt_ext
        router = self._attachment_router
        if router is None:
            return None
        try:
            if router.peek_directive(f"channel-telegram-{chat_id}") is None:
                return None
        except Exception:
            log.debug("directive peek failed for document claim", exc_info=True)
            return None
        name = str(document.get("file_name") or "")
        if "." in name:
            ext = name[name.rfind("."):].lower()
            # Bound the suffix — a "file.this.is.not.an.extension" name must
            # not become part of the on-disk filename.
            if 2 <= len(ext) <= 12 and ext[1:].isalnum():
                return ext
        return ".bin"

    async def _handle_document(
        self,
        *,
        document: dict[str, Any],
        sender_id: str,
        chat_id: str,
        caption: str,
    ) -> str | None:
        """Download a receipt sent as a FILE (uncompressed), save it to
        finance/inbox/ with its real extension, and run the same ingest +
        reply path as ``_handle_photo``.

        This is the high-fidelity route: Telegram recompresses photos
        server-side, so a long receipt sent as a photo arrives with the very
        detail the model needs already destroyed. Never raises.
        """
        if self._receipt_ingest is None or self._vault_paths is None:
            return None
        # Same gate the caller used — receipt-shaped, or explicitly routed.
        ext = self._claimable_document_ext(document, chat_id)
        if ext is None:
            return None
        file_id = document.get("file_id")
        if not file_id:
            return None
        if (document.get("file_size") or 0) > _MAX_PHOTO_BYTES:
            return (
                "That file is too large to process as a receipt "
                f"(over {_MAX_PHOTO_BYTES // (1024 * 1024)} MB). "
                "Try exporting it at a lower resolution first."
            )

        bytes_data = await self._download_telegram_file(file_id)
        if bytes_data is None:
            return "I couldn't download that file from Telegram. Please try again."

        return await self._deliver_attachment(
            data=bytes_data,
            ext=ext,
            sender_id=sender_id,
            chat_id=chat_id,
            caption=caption,
            # Only images render inline in the chat mirror; a PDF has no
            # preview, so it is mirrored as text rather than a broken embed.
            inline_preview=ext != ".pdf",
        )

    # ------------------------------------------------------------------
    # Routing + delivery (2026-08-09)
    # ------------------------------------------------------------------

    async def _resolve_route(
        self, *, chat_id: str, caption: str,
        data: bytes | None = None, ext: str = "",
    ) -> tuple[str, str, str, str, IntentVerdict | None]:
        """``(destination, target, target_label, source, verdict)``.

        Priority is the router's ``resolution_order`` — an explicit chat
        directive, then the caption's own cues, then the LLM intent tier,
        then the default. Consuming the directive here is what makes it
        one-shot: the NEXT photo after this one is a receipt again unless the
        user says otherwise.

        The ``verdict`` is non-None only on the ``intent`` route, and it
        carries what the model READ — the item text for a buy/do capture and
        the description of the image — because the delivery step needs both
        and re-asking a model for what it already said would be absurd.

        Degrades to ``("finance", "", "", "default", None)`` whenever the
        router is unwired or throws, which is exactly the pre-routing
        behaviour.
        """
        router = self._attachment_router
        if router is None:
            return ("finance", "", "", "default", None)
        conv_id = f"channel-telegram-{chat_id}"
        try:
            for step in router.resolution_order():
                if step == "directive":
                    directive = router.consume_directive(conv_id)
                    if directive is not None:
                        return (
                            directive.destination,
                            directive.target,
                            directive.target_label,
                            # A LOCKED directive reports itself separately so
                            # the reply can say the lock is still on. A lock
                            # the user can't see is one they can't turn off.
                            "lock" if directive.sticky else "directive",
                            None,
                        )
                elif step == "caption" and caption.strip():
                    hit = await self._classify_caption(router, conv_id, caption)
                    if hit is not None:
                        return (hit.destination, hit.target, hit.target_label, "caption", None)
                elif step == "intent":
                    verdict = await self._classify_intent(
                        caption=caption, data=data, ext=ext,
                    )
                    if verdict is not None:
                        return (
                            verdict.destination, verdict.target,
                            verdict.target_label, "intent", verdict,
                        )
                elif step == "default":
                    break
            return (router.default_destination(), "", "", "default", None)
        except Exception:
            log.exception("Attachment route resolution failed — defaulting to finance")
            return ("finance", "", "", "default", None)

    async def _classify_intent(
        self, *, caption: str, data: bytes | None, ext: str,
        description: str = "",
    ) -> IntentVerdict | None:
        """Ask the model what this attachment is for. ``None`` to fall through.

        Two shapes: with ``data`` it is a vision call; with ``description``
        alone it re-reads a reading something else already produced (the
        receipt extractor's not-a-receipt reason), at no extra model cost.

        Destinations whose delivery path is NOT wired in this channel are
        removed from the candidate map before the call, so the model is never
        offered a destination that would land the user's photo nowhere.
        """
        classifier = self._intent_classifier
        if classifier is None:
            return None
        candidates: dict[str, list[dict]] = {}
        provider = self._routing_candidates
        if provider is not None:
            try:
                candidates = await asyncio.to_thread(provider) or {}
            except Exception:
                log.debug("routing candidate collection failed", exc_info=True)
        try:
            return await classifier.classify(
                caption=caption, image_bytes=data, ext=ext,
                description=description, candidates=candidates,
            )
        except Exception:
            # The classifier is documented fail-soft, so reaching here means
            # a bug in it rather than a model problem. Still must not cost
            # the user their photo.
            log.exception("Attachment intent classification raised — using the default route")
            return None

    def _open_loop_deliverable(self) -> bool:
        """Whether the ``open_loop`` destination can actually be executed here.

        The ledger needs a reader AND a writer. Without them the capture
        would fail after the photo had already been moved out of finance,
        which is the worst of both worlds — so the destination is refused up
        front and the route falls through to the default instead.
        """
        return self._vault_reader is not None and self._vault_writer is not None

    async def _classify_caption(
        self, router: AttachmentRouter, conv_id: str, caption: str,
    ) -> RoutingDirective | None:
        """Caption cues + project/KB name resolution, off the event loop.

        ``list_kbs`` walks the filesystem (~1 s cold), so the candidate
        lookup runs in a worker thread — a caption cue must never stall the
        webhook handler.
        """
        candidates: dict[str, list[dict]] = {}
        provider = self._routing_candidates
        if provider is not None:
            try:
                candidates = await asyncio.to_thread(provider) or {}
            except Exception:
                log.debug("routing candidate collection failed", exc_info=True)
        return router.classify_caption(
            caption, conversation_id=conv_id, candidates=candidates,
        )

    async def _deliver_attachment(
        self,
        *,
        data: bytes,
        ext: str,
        sender_id: str,
        chat_id: str,
        caption: str,
        inline_preview: bool,
    ) -> str | None:
        """Decide what this attachment is FOR, put it there, and say so.

        The finance branch is byte-for-byte the old behaviour. The knowledge
        branches write into the destination's own inbox, where the KB /
        watcher pipeline picks the file up on its next pass — the reply names
        the actual path so a wrong route is visible and correctable rather
        than silent (Rule 26).
        """
        if self._vault_paths is None:
            return None

        destination, target, target_label, source, verdict = await self._resolve_route(
            chat_id=chat_id, caption=caption, data=data, ext=ext,
        )
        router = self._attachment_router
        # A destination this channel cannot execute must never be routed to —
        # the photo would land somewhere with nothing to pick it up, which is
        # worse than the default it replaced (Rule 26).
        if destination == "open_loop" and not self._open_loop_deliverable():
            log.warning(
                "open_loop route refused — vault reader/writer not wired; "
                "falling back to the default destination",
            )
            destination, target, target_label, source, verdict = (
                (router.default_destination() if router else "finance"),
                "", "", "default", None,
            )
        if destination == "finance" or router is None:
            logical_dir = "finance/inbox"
        else:
            logical_dir = router.inbox_path(destination, target)

        try:
            inbox_path: Path = self._vault_paths.resolve(logical_dir)
        except Exception:
            log.exception("Could not resolve attachment inbox %s", logical_dir)
            return f"I couldn't work out where to file that ({logical_dir})."
        inbox_path.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H%M%S")
        stem = f"telegram-{sender_id or 'user'}-{timestamp}"
        # The name is second-resolution, so two attachments sent in the same
        # second collide — and `write_bytes` overwrites in silence. Sending
        # three photos in one burst kept ONE. Suffix instead: a lost receipt
        # is invisible until the user goes looking for a transaction that was
        # never drafted. (Same guard the re-file path already had.)
        target_file = inbox_path / f"{stem}{ext}"
        seq = 1
        while target_file.exists():
            target_file = inbox_path / f"{stem}-{seq}{ext}"
            seq += 1
        filename = target_file.name
        try:
            target_file.write_bytes(data)
        except OSError as exc:
            log.exception("Failed to write Telegram attachment to %s", target_file)
            return f"Couldn't save that file: {exc}"

        logical_path = f"{logical_dir}/{filename}"
        log.info(
            "Telegram attachment %s → %s (destination=%s target=%s via %s)",
            filename, logical_dir, destination, target or "-", source,
        )

        # Mirror BEFORE any pipeline runs so the user's message shows up in
        # the web chat immediately, even when the LLM call is slow.
        if inline_preview:
            await self._mirror_photo_to_chat(
                chat_id=chat_id,
                filename=filename,
                caption=caption,
                destination=destination,
                logical_path=logical_path,
            )

        if destination == "finance":
            result = await self._receipt_ingest.ingest(
                target_file, source_logical_path=logical_path,
            )
            # A refusal is not the end of the road (2026-08-16). When the
            # extractor says "this is not a receipt", it has just READ the
            # image and described it — re-routing on that sentence costs no
            # second vision call, and it is the only thing standing between
            # the user and being asked to do the classifying themselves.
            rescue = await self._reroute_refused_receipt(
                result=result, route_source=source, caption=caption,
                current_file=target_file, logical_path=logical_path,
                chat_id=chat_id,
            )
            if rescue is not None:
                reply = rescue
            else:
                reply = self._format_receipt_reply(result, caption)
                draft = getattr(result, "draft", None)
                self._record_delivery(
                    chat_id=chat_id,
                    filename=filename,
                    logical_path=logical_path,
                    destination=destination,
                    target=target,
                    draft_id=str(getattr(draft, "draft_id", "") or ""),
                    caption=caption,
                )
        elif destination == "open_loop":
            reply = await self._deliver_open_loop(
                verdict=verdict,
                logical_path=logical_path,
                caption=caption,
                chat_id=chat_id,
                filename=filename,
                source=source,
            )
        else:
            reply = self._format_filed_reply(
                destination=destination,
                target=target,
                target_label=target_label,
                source=source,
                logical_path=logical_path,
            )
            self._record_delivery(
                chat_id=chat_id,
                filename=filename,
                logical_path=logical_path,
                destination=destination,
                target=target,
                draft_id="",
                caption=caption,
            )

        await self._mirror_reply_to_chat(chat_id=chat_id, reply=reply)
        return reply

    def _record_delivery(self, *, chat_id: str, **kwargs: Any) -> None:
        """Remember where this attachment went so the user can correct it.

        Best-effort: a failure here costs the ``route_attachment(when="last")``
        correction path, never the delivery that already happened.
        """
        if self._attachment_router is None:
            return
        try:
            self._attachment_router.record_delivery(
                f"channel-telegram-{chat_id}", **kwargs,
            )
        except Exception:
            log.debug("Failed to record attachment delivery", exc_info=True)

    async def _deliver_open_loop(
        self,
        *,
        verdict: IntentVerdict | None,
        logical_path: str,
        caption: str,
        chat_id: str,
        filename: str,
        source: str,
    ) -> str:
        """Add the photographed thing to the user's buy/do list, and say so.

        The photo is already on disk at ``logical_path``; this adds the ITEM,
        which is the half that makes the destination worth having. A photo
        filed with no list entry is a photo the user has to go looking for.

        Reports added vs already-known separately, because ``capture_open_loop``
        does and for the same reason: telling someone you noted something you
        did not note is the fabricated-capability failure (Rule 16).
        """
        item_text = (verdict.item_text if verdict else "").strip()
        if not item_text:
            # Reached when a `route_attachment` DIRECTIVE named this
            # destination — the directive tier never sees the image, so it
            # cannot produce an item. The caption is the user's own words and
            # the best available item; with neither, say plainly that the
            # photo is filed and the item is not, rather than inventing one.
            item_text = caption.strip()
        if not item_text:
            return (
                "\U0001f4c1 Photo saved to `" + logical_path + "`.\n\n"
                "I didn't add anything to your buy/do list — there was no "
                "caption and I have no reading of the image to name the item. "
                "Reply with what it is (\"chainsaw chain\") and I'll add it."
            )

        from agntspace.memory.open_loops import capture_attachment_loop

        try:
            added, total = await capture_attachment_loop(
                self._vault_reader,
                self._vault_writer,
                item_text=item_text,
                category=(verdict.category if verdict else ""),
                attachment_logical_path=logical_path,
                caption=caption,
                root_dir=self._root_dir,
            )
        except Exception:
            # The photo IS saved — say that, and do not claim the capture.
            log.exception("open-loop capture failed for %s", logical_path)
            return (
                "\U0001f4c1 Photo saved to `" + logical_path + "`, but I "
                "couldn't add it to your buy/do list — the list didn't accept "
                f"the write. The item would have been: **{item_text}**.\n\n"
                "Tell me to add it and I'll retry."
            )

        self._record_delivery(
            chat_id=chat_id,
            filename=filename,
            logical_path=logical_path,
            destination="open_loop",
            target="",
            draft_id="",
            caption=caption,
        )

        head = (
            f"\U0001f6d2 Added to your buy/do list: **{item_text}**"
            if added else
            f"ℹ️ **{item_text}** was already on your buy/do list — nothing added."
        )
        lines = [head, ""]
        if added and total:
            lines.append(f"{total} open item(s) on the list now.")
        lines.append(f"**Photo saved to:** `{logical_path}`")
        if verdict and verdict.shows:
            # Say what was READ, always. This is the sentence that makes a
            # wrong route obvious at a glance instead of three weeks later.
            lines.append(f"_I read the picture as: {verdict.shows}_")
        if source in ("intent", "rescue"):
            lines.append(
                "_Wrong? Reply \"receipt\" — or name a project — and I'll move it._"
            )
        return "\n".join(lines)

    async def _reroute_refused_receipt(
        self,
        *,
        result: IngestResult,
        route_source: str,
        caption: str,
        current_file: Path,
        logical_path: str,
        chat_id: str,
    ) -> str | None:
        """Rescue a photo the receipt extractor refused. ``None`` = no rescue.

        The extractor's ``not_a_receipt`` reason is an accurate description of
        the image — "This is a photo of BILTEMA saw chain packaging" — and
        before 2026-08-16 it was spent on an error message and discarded. Here
        it becomes the input to a TEXT classification: no second vision call,
        no extra cost, and the difference between "tell me where this goes"
        and "filed, here's what I did".

        Rescues ONLY routes nobody chose (``route_source == "default"``). A
        user who captioned it "kvitto", set a directive, or locked finance
        said what they wanted; silently re-filing that photo would be the
        agent overriding a clear instruction, which is a worse failure than
        the one this fixes.
        """
        failure = getattr(result, "failure", None)
        if failure is None or getattr(failure, "kind", "") != "not_a_receipt":
            return None
        if route_source != "default":
            return None
        if self._intent_classifier is None:
            return None

        description = str(getattr(failure, "reason", "") or "").strip()
        if not description:
            return None
        verdict = await self._classify_intent(
            caption=caption, data=None, ext="", description=description,
        )
        if verdict is None or verdict.destination == "finance":
            return None
        if verdict.destination == "open_loop" and not self._open_loop_deliverable():
            return None

        router = self._attachment_router
        if router is None:
            return None
        new_dir = router.inbox_path(verdict.destination, verdict.target)
        moved_logical = self._move_attachment(current_file, logical_path, new_dir)
        if moved_logical is None:
            return None  # honest refusal message wins over a half-done move
        # The chat mirror linked this photo as /api/finance/photo/<name>
        # before it left finance; record where it went so that link loads.
        remember = getattr(self._receipt_ingest, "record_photo_move", None)
        if remember is not None:
            await remember(logical_path, moved_logical)

        if verdict.destination == "open_loop":
            return await self._deliver_open_loop(
                verdict=verdict, logical_path=moved_logical, caption=caption,
                chat_id=chat_id, filename=Path(moved_logical).name,
                source="rescue",
            )
        self._record_delivery(
            chat_id=chat_id,
            filename=Path(moved_logical).name,
            logical_path=moved_logical,
            destination=verdict.destination,
            target=verdict.target,
            draft_id="",
            caption=caption,
        )
        reply = self._format_filed_reply(
            destination=verdict.destination,
            target=verdict.target,
            target_label=verdict.target_label,
            source="intent",
            logical_path=moved_logical,
        )
        if verdict.shows:
            reply += f"\n_Not a receipt — I read it as: {verdict.shows}_"
        return reply

    def _move_attachment(
        self, current_file: Path, logical_path: str, new_logical_dir: str,
    ) -> str | None:
        """Move a delivered attachment to another inbox. ``None`` on failure.

        Tolerates the file having already moved — the finance watcher parks
        an unreadable receipt in ``finance/inbox/quarantine/`` — by looking
        there before giving up. Returning ``None`` rather than raising is
        deliberate: the caller then falls back to the honest refusal message,
        which is worse for the user than a rescue but strictly better than a
        reply describing a move that did not happen.
        """
        import shutil

        if self._vault_paths is None:
            return None
        src = current_file
        if not src.is_file():
            parked = src.parent / "quarantine" / src.name
            if not parked.is_file():
                log.info("rescue: %s is no longer where it was delivered", src)
                return None
            src = parked
        try:
            dest_dir: Path = self._vault_paths.resolve(new_logical_dir)
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / src.name
            seq = 1
            stem, suffix = dest.stem, dest.suffix
            while dest.exists():
                dest = dest_dir / f"{stem}-{seq}{suffix}"
                seq += 1
            # shutil.move, not Path.replace: the vault's inboxes can sit on
            # different mounts, where replace() raises EXDEV.
            shutil.move(str(src), str(dest))
        except Exception:
            log.exception("rescue: could not move %s to %s", src, new_logical_dir)
            return None
        log.info("rescue: moved %s out of finance to %s", logical_path, new_logical_dir)
        return f"{new_logical_dir}/{dest.name}"

    def _format_filed_reply(
        self,
        *,
        destination: str,
        target: str,
        target_label: str,
        source: str,
        logical_path: str,
    ) -> str:
        """Reply for a non-finance destination.

        Names the destination, the target and the path, and — when the route
        came from a caption rather than an explicit instruction — says so,
        because a guessed route the user can't see is a route they can't
        correct.
        """
        router = self._attachment_router
        label = router.destination_label(destination) if router else destination
        where = target_label or target
        head = f"\U0001f4c1 Filed as {label}"
        if where:
            head += f" for **{where}**"
        lines = [head + ".", "", f"**Saved to:** `{logical_path}`"]
        if not target and destination in ("project", "knowledge"):
            lines.append(
                "**Note:** you didn't name one, so it went to the general inbox. "
                "Tell me which project or knowledge base and I'll move it."
            )
        if source == "caption":
            lines.append(
                "_Routed from your caption. Say \"that was a receipt\" if I got it wrong._"
            )
        elif source == "intent":
            # Say a model made this call. A route the user can't tell from a
            # rule-based one is a route they don't know to double-check.
            lines.append(
                "_I read the picture and your caption to decide this. "
                "Say \"that was a receipt\" — or name a project — if I got it wrong._"
            )
        elif source == "lock":
            # Say the lock is ON, every time it fires. The user asked for a
            # mode; a mode they can't see is one they can't turn off, and a
            # silent lock misfiling a real receipt later is worse than the
            # bug this whole feature fixes.
            lines.append(
                "_\U0001f512 Lock is on — every image goes here until you say "
                "\"back to normal\"._"
            )
        lines.append("I'll pick it up on the next knowledge pass — it was NOT read as a receipt.")
        return "\n".join(lines)

    async def _mirror_photo_to_chat(
        self,
        *,
        chat_id: str,
        filename: str,
        caption: str,
        destination: str = "finance",
        logical_path: str = "",
    ) -> None:
        """Write the user's photo as a chat message in the channel-telegram
        conversation, with the image riding in the message's provenance
        ``attachments`` — the slot a web-chat upload uses, and the ONLY thing
        the user bubble renders as an image (its text is plain, never
        markdown: the old ``![Receipt](…)`` embed showed as literal text).

        The attachment is a same-origin URL, not inline bytes. A receipt
        loads through ``/api/finance/photo/{filename}`` (the finance-only
        resolver, untouched); everything else through
        ``/api/attachment/preview/{logical_path}`` — the confined resolver
        over every root the attachment router files into (2026-09-07; before
        it a project-filed photo mirrored as text, because no endpoint could
        serve it). A PDF is mirrored as text only: the gallery is an image
        gallery. ``mirrored_attachment`` makes both calls.

        Provenance ``kind`` is ``channel_attachment``, NOT ``channel``:
        ``ConversationMemory._replay_envelope`` re-envelopes ``channel`` rows
        as untrusted external content, and this row is the user's own photo.

        No-op when ConversationMemory is unwired or the write fails — the
        Telegram-side reply still happens; we just don't have a web mirror.
        """
        if self._conversation_memory is None or not chat_id:
            return
        conv_id = f"channel-telegram-{chat_id}"
        attachment = mirrored_attachment(
            filename=filename, logical_path=logical_path, destination=destination,
        )
        noun = "an image" if attachment else "a file"
        body = f"\U0001f4ce Sent {noun}: `{filename}`"
        if caption:
            body = f"{body}\n\n{caption}"
        provenance: dict[str, Any] = {
            "kind": "channel_attachment",
            "source_channel": "telegram",
            "destination": destination,
            "path": logical_path,
        }
        if attachment:
            provenance["attachments"] = [attachment]
        try:
            await self._conversation_memory.add_message(
                conv_id, "user", body, provenance=provenance,
            )
        except Exception:
            log.exception("Failed to mirror Telegram photo to chat %s", conv_id)

    async def _mirror_reply_to_chat(
        self,
        *,
        chat_id: str,
        reply: str | None,
    ) -> None:
        """Write the assistant reply (draft summary) into the same chat."""
        if self._conversation_memory is None or not chat_id or not reply:
            return
        conv_id = f"channel-telegram-{chat_id}"
        try:
            await self._conversation_memory.add_message(conv_id, "assistant", reply)
        except Exception:
            log.exception("Failed to mirror Telegram reply to chat %s", conv_id)

    async def _download_telegram_file(self, file_id: str) -> bytes | None:
        """Two-step Telegram file download: getFile → file URL → bytes.

        Returns None on any failure (network, 4xx, oversized response,
        invalid file_id). Logs the failure for diagnostics; never raises.
        """
        try:
            async with httpx.AsyncClient(timeout=_FILE_DOWNLOAD_TIMEOUT) as client:
                # Step 1: getFile to resolve file_path
                resp = await client.post(
                    f"{self._base_url}/getFile",
                    json={"file_id": file_id},
                )
                data = resp.json()
                if not data.get("ok"):
                    log.warning("Telegram getFile failed: %s", data.get("description"))
                    return None
                file_path = data.get("result", {}).get("file_path")
                if not file_path:
                    return None
                # Step 2: download bytes
                file_url = f"{self._file_url_base}/{file_path}"
                file_resp = await client.get(file_url)
                if file_resp.status_code != 200:
                    log.warning(
                        "Telegram file download returned %s for %s",
                        file_resp.status_code,
                        file_id,
                    )
                    return None
                payload = file_resp.content
                if len(payload) > _MAX_PHOTO_BYTES:
                    log.warning(
                        "Telegram file %s is %d bytes — over cap, dropping",
                        file_id,
                        len(payload),
                    )
                    return None
                return payload
        except Exception:
            log.exception("Telegram file download crashed for file_id=%s", file_id)
            return None

    @staticmethod
    def _format_receipt_reply(result: IngestResult, caption: str) -> str:
        """Render the IngestResult as a Telegram-friendly summary.

        Markdown-ish; ``send_message`` retries plain-text on parse failure.
        Always honest about what the pipeline saw — audit flags surface
        verbatim so the user knows which fields to verify at /finance.
        """
        # Engine error path — honor the structured ExtractionFailure when
        # the pipeline produced one (2026-05-29). Single-string error
        # branch stays as the fallback for legacy code paths and stub
        # IngestResult shapes (tests) that don't carry the field.
        failure_obj = getattr(result, "failure", None)
        if failure_obj is not None:
            f = failure_obj
            # Friendly intro per failure kind. Closed enum keeps these
            # consistent — adding a new kind requires extending this map.
            intros = {  # arch:deterministic — tied 1:1 to _FAILURE_KINDS
                "vision_call_failed":       "⚠️ I couldn't read this receipt. The vision model returned an error.",
                "empty_response":           "⚠️ The model returned an empty response on this receipt.",
                "no_json_found":            "⚠️ I couldn't parse this receipt — the model returned prose, not the JSON schema.",
                "truncated":                "⚠️ This receipt was unusually long and the model's JSON got cut off before finishing.",
                "json_decode_failed":       "⚠️ I couldn't parse the receipt extraction — the JSON was malformed.",
                "model_refused_unreadable": "⚠️ The model couldn't read this receipt clearly.",
                "not_a_receipt":            "\U0001f4c1 That doesn't look like a receipt, so I haven't made a transaction from it.",
                "no_vision_model":          "⚠️ No vision-capable model is installed, so I can't read receipt photos yet.",
                "pdf_no_text_layer":        "⚠️ This PDF has no readable text layer (it's a scan).",
                # Distinct from the above: the scan path exists now, so this
                # only fires when the pages could not be RENDERED at all —
                # a damaged or password-protected file.
                "pdf_render_failed":        "⚠️ I couldn't open this PDF's pages to read them.",
                "pdf_text_call_failed":     "⚠️ The text model failed on this PDF receipt.",
                "ocr_text_call_failed":     "⚠️ The vision model couldn't read this receipt and the OCR-text fallback also failed.",
                "file_read_failed":         "⚠️ I received your photo but couldn't read it from disk.",
                "unsupported_filetype":     "⚠️ I can't process this file type as a receipt.",
            }
            intro = intros.get(f.kind, "⚠️ I couldn't process this receipt.")
            body = (
                f"{intro}\n\n"
                f"**Why:** {f.reason}\n"
                f"**What to do:** {f.suggested_action}"
            )
            # A non-receipt is not a failed receipt — the file is sitting in
            # the vault and the only missing thing is where it belongs. Say
            # so, and name the way to say it. Before this split, a photo of
            # a lock was answered with "send the original receipt photo
            # instead", which is advice for a problem the user did not have.
            if f.kind == "not_a_receipt":
                body += (
                    "\n\nThe image is saved. Reply with where it belongs — "
                    "the project or knowledge-base name alone is enough "
                    "(\"Felicia\") — and I'll move it out of finance. Tip: a "
                    "caption naming the project routes the photo there "
                    "directly next time."
                )
            return body
        if result.error:
            return (
                f"I received your photo but couldn't process it as a receipt: "
                f"`{result.error}`."
            )
        draft = result.draft
        if draft is None:
            return "I received your photo but the pipeline returned no draft."

        # Idempotent dedup path — same image, already on file. The ingest
        # engine populates ``draft.draft_id`` with the existing
        # transaction's id (see ReceiptIngest._find_existing_by_hash).
        if result.deduplicated:
            return (
                f"ℹ️ I've seen this receipt before — it's already in the ledger "
                f"as `{draft.draft_id}`. No new draft created."
            )

        # Multi-receipt split (2026-08-16): ONE photo → several drafts. Say
        # so and list each — reporting only the first would tell the user a
        # three-receipt photo produced one draft, which is the exact
        # confusion the split exists to end.
        drafts = list(getattr(result, "drafts", None) or [])
        if len(drafts) > 1:
            lines = [f"✅ **Drafted {len(drafts)} receipts** from one photo:"]
            for n, d in enumerate(drafts, start=1):
                m = d.merchant_raw or "(unreadable merchant)"
                tot = (
                    f"{d.total} {d.currency}".strip()
                    if d.total != "0.00" or d.currency else "(unreadable total)"
                )
                lines.append(f"{n}. {m} — {tot}, {len(d.items)} item(s), `{d.draft_id}`")
            lines.append("")
            lines.append("Review each at /finance. If it split wrong, reject and re-send the photo.")
            if caption:
                lines.append(f"• Note: {caption}")
            return "\n".join(lines)

        merchant = draft.merchant_raw or "(unreadable merchant)"
        total = (
            f"{draft.total} {draft.currency}".strip()
            if draft.total != "0.00" or draft.currency
            else "(unreadable total)"
        )
        flags = list(draft.audit_flags or ())
        lines = [
            f"✅ **Drafted** {merchant}",
            f"• Date: {draft.txn_date or '(unreadable)'}",
            f"• Total: {total}",
            f"• Items: {len(draft.items)}",
        ]
        if draft.payment_method:
            lines.append(f"• Payment: {draft.payment_method}")
        if flags:
            lines.append(f"• Audit flags: `{', '.join(flags)}`")
        if caption:
            lines.append(f"• Your note: {caption}")
        lines.append("")
        lines.append(f"Review and approve at /finance (draft id: `{draft.draft_id}`).")
        return "\n".join(lines)


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _split_message(text: str) -> list[str]:
    """Split long text into chunks that fit Telegram's per-message limit."""
    if len(text) <= _MAX_MSG_LEN:
        return [text]

    chunks: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= _MAX_MSG_LEN:
            chunks.append(remaining)
            break

        split_at = _MAX_MSG_LEN
        for sep in ("\n\n", "\n", " "):
            idx = remaining.rfind(sep, 0, _MAX_MSG_LEN)
            if idx > _MAX_MSG_LEN // 2:
                split_at = idx + len(sep)
                break

        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:]

    return chunks
