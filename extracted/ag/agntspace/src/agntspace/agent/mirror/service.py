"""MirrorService — the single path that delivers an owner turn OUT to a
messaging channel, with the owner-scope gate, loop guard, and Rule-13
accountability event applied in one place.

Phase 1 scope (2026-07-06): deliver a web-composed turn on a
``channel-<name>-<chat_id>`` thread out to that originating channel
(Telegram). This closes the direction that was entirely missing —
before this, typing in the web view of a channel thread saved the reply
to the DB but never sent it to the phone.

Loop safety: this service is the ONLY outbound-mirror send path, and it
(a) never targets the origin surface, (b) refuses to act on a turn whose
provenance is ``kind == "mirrored"`` (a mirror copy is terminal and can
never spawn another send). Together with the fact that a bot never
receives its own outgoing message back through its poller, loops are
impossible by construction.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from agntspace.agent.mirror.scope import WEB_SURFACE, is_owner_surface, parse_surface
from agntspace.channels.destination import destination_from_conversation
from agntspace.channels.outbound import send_stateless

log = logging.getLogger(__name__)

# Prefix applied to the owner's OWN desktop-typed message when it is
# echoed to a channel where the agent posts AS THE BOT (owner decision
# D4, 2026-07-06 — echo my messages too). i18n + a user toggle live in
# Phase 4 alongside the other mirror settings; kept inline for Phase 1
# to match the existing inline channel-reply text in telegram.py.
_ECHO_PREFIX = "\U0001f5a5️ (you, via desktop): "  # 🖥️ (you, via desktop):

# Contract action gating every outbound mirror send. Allow-listed
# because it is the OWNER talking to their OWN agent — a user-initiated
# action, never trust-gated (see CONTRACT.md). Mapped to the
# "Communication" trust domain in domains.yaml.
CONTRACT_ACTION = "mirror_message"


@dataclass
class MirrorDelivery:
    """Outcome of one outbound-mirror attempt, for logging + tests."""

    attempted: bool
    surface: str
    chat_id: str | None
    delivered: int = 0
    failed: int = 0
    reason: str = ""


class MirrorService:
    """Delivers owner turns out to the owner's channel surfaces."""

    def __init__(
        self,
        *,
        credential_store: object | None,
        settings_service: object | None = None,
        activity: object | None = None,
        contract: object | None = None,
    ) -> None:
        self._credential_store = credential_store
        self._settings_service = settings_service
        self._activity = activity
        self._contract = contract

    async def deliver_web_turn(
        self,
        *,
        conversation_id: str,
        user_text: str,
        assistant_text: str,
        echo_own_message: bool = True,
        origin_provenance: dict | None = None,
    ) -> MirrorDelivery:
        """Deliver a web-composed turn to its originating channel.

        Called after a web chat turn completes. If the conversation is a
        channel-linked owner thread, sends the owner's message (echoed,
        when ``echo_own_message``) and the agent's reply to that channel.
        No-op for plain web conversations (Phase 1 has no web-main->channel
        fan-out — that is Phase 3) and for non-owner threads.

        Never raises. Returns a :class:`MirrorDelivery` describing what
        happened so the caller / tests can assert on it.
        """
        surface, chat_id = parse_surface(conversation_id)

        # Plain web conversation: nothing to deliver in Phase 1.
        if surface == WEB_SURFACE:
            return MirrorDelivery(False, surface, chat_id, reason="web_origin_no_peer_phase1")

        # Loop guard: a turn that is itself a mirror copy is terminal.
        if origin_provenance and origin_provenance.get("kind") == "mirrored":
            return MirrorDelivery(False, surface, chat_id, reason="skip_mirrored_copy")

        # Owner-scope gate: only the owner's own thread mirrors.
        if not is_owner_surface(surface, chat_id, credential_store=self._credential_store):
            return MirrorDelivery(False, surface, chat_id, reason="not_owner_surface")

        # Contract gate (Rule 3) — allow-listed, so this passes for the
        # owner; a blocked/removed action stops the send cleanly.
        if not self._contract_allows():
            return MirrorDelivery(False, surface, chat_id, reason="contract_blocked")

        delivered = 0
        failed = 0
        destination = destination_from_conversation(conversation_id)
        context = {"thread_id": destination.thread_id} if destination and destination.thread_id else {}
        # Owner's own message first (echo), then the agent reply — mirrors
        # the natural chat order on the phone.
        if echo_own_message and user_text:
            ok = await send_stateless(
                surface, chat_id, f"{_ECHO_PREFIX}{user_text}",
                credential_store=self._credential_store,
                settings_service=self._settings_service,
                **context,
            )
            delivered += int(ok)
            failed += int(not ok)
        if assistant_text:
            ok = await send_stateless(
                surface, chat_id, assistant_text,
                credential_store=self._credential_store,
                settings_service=self._settings_service,
                **context,
            )
            delivered += int(ok)
            failed += int(not ok)

        self._log(surface, chat_id, delivered, failed)
        return MirrorDelivery(True, surface, chat_id, delivered=delivered, failed=failed)

    # ------------------------------------------------------------------

    def _contract_allows(self) -> bool:
        if self._contract is None:
            return True
        try:
            result = self._contract.check(CONTRACT_ACTION)
            # ContractEnforcer.check returns an object with .allowed (or a
            # requires_confirmation path). Treat only an explicit block as
            # a stop — a confirm falls through to allow because the owner
            # already initiated the turn.
            return not getattr(result, "blocked", False)
        except Exception:
            log.debug("mirror contract check failed; allowing owner-initiated send", exc_info=True)
            return True

    def _log(self, surface: str, chat_id: str | None, delivered: int, failed: int) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                "communication",
                "message_mirrored",
                f"Mirrored web turn to {surface}",
                {
                    "surface": surface,
                    "chat_id": chat_id,
                    "delivered": delivered,
                    "failed": failed,
                },
                importance="medium" if failed else "low",
            )
        except Exception:
            log.debug("mirror activity log failed", exc_info=True)
