"""Needs-you notifier (A2, 2026-09-02) — "only come back when something needs
your approval" has to REACH the user.

A confirmation ask used to travel only on the open chat socket; if the tab
was closed the ask expired unanswered and the agent simply asked again next
time. Now a new ask is pushed to the user's phone: Telegram first, with the
Allow once / Always allow / Deny buttons (``confirmation_callbacks``), else
the plain-text delivery layer any other channel supports.

Quiet hours are the user's choice and win: an ask that arrives inside the
window is DEFERRED (an event says so) and, if it expires before they look,
the agent asks again on the next turn — the gate fails closed, never open.
"nobody reachable" is likewise an event, never silence (Rule 26).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

log = logging.getLogger(__name__)

PURPOSE = "confirmation-requested"


class NeedsYouNotifier:
    def __init__(
        self,
        *,
        channels: Any,
        credential_store: Any = None,
        settings_service: Any = None,
        skill_loader: Any = None,
        activity: Any = None,
    ) -> None:
        self._channels = channels
        self._creds = credential_store
        self._settings = settings_service
        self._skills = skill_loader
        self._activity = activity

    # ── entry points ────────────────────────────────────────────────────

    def on_confirmation_requested(self, pending: Any) -> None:
        """Gate hook (sync): schedule the push on the running loop."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        task = loop.create_task(self.notify_confirmation(pending))
        task.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)

    async def notify_confirmation(self, pending: Any) -> dict[str, Any]:
        from agntspace.activity.delivery import (
            _pierces,
            deliver_to_user,
            is_quiet_now,
            load_quiet_hours,
        )
        from agntspace.infra.i18n import t

        text = t(
            "needs_you.confirmation",
            tool=str(getattr(pending, "tool_name", "") or ""),
            summary=str(getattr(pending, "summary", "") or "").strip() or "-",
        )
        cfg = load_quiet_hours(self._skills)
        if is_quiet_now(cfg) and not _pierces(cfg, PURPOSE):
            self._log("needs_you_deferred",
                      f"Approval ask not pushed (quiet hours): {getattr(pending, 'tool_name', '')}",
                      {"conversation_id": getattr(pending, "conversation_id", ""),
                       "contract_action": getattr(pending, "contract_action", "")}, "medium")
            return {"status": "deferred"}

        from agntspace.security.confirmation_callbacks import keyboard_for
        labels = {"allow_once": t("needs_you.allow_once"), "allow_always": t("needs_you.allow_always"),
                  "deny": t("needs_you.deny")}
        buttons = keyboard_for(
            str(getattr(pending, "conversation_id", "")),
            always_allowed=bool(getattr(pending, "always_allowed", False)), labels=labels,
        )
        if await self._send_telegram_buttons(text, buttons):
            self._log("needs_you_sent", f"Approval ask pushed to Telegram: {getattr(pending, 'tool_name', '')}",
                      {"channel": "telegram", "conversation_id": getattr(pending, "conversation_id", "")}, "medium")
            return {"status": "sent", "channel": "telegram"}

        result = await deliver_to_user(
            self._channels, text, purpose=PURPOSE, activity=self._activity, quiet_hours=cfg,
        )
        if result.get("status") != "sent":
            self._log("needs_you_queued",
                      "Approval ask could not reach the user on any channel — it waits in the chat "
                      "(and expires on its TTL; the agent asks again next turn)",
                      {"attempted": result.get("attempted", []),
                       "conversation_id": getattr(pending, "conversation_id", "")}, "high")
        return result

    # ── transport ───────────────────────────────────────────────────────

    async def _send_telegram_buttons(self, text: str, buttons: list) -> bool:
        channel = None
        try:
            channel = self._channels.get_channel("telegram") if self._channels is not None else None
        except Exception:
            channel = None
        if channel is not None and getattr(channel, "is_connected", False):
            chat_id = getattr(channel, "_chat_id", "") or ""
            if chat_id and hasattr(channel, "send_message_with_buttons"):
                try:
                    return bool(await channel.send_message_with_buttons(chat_id, text, buttons))
                except Exception:
                    log.debug("needs-you: live telegram send failed", exc_info=True)
        # No live poller in this process (multiplexed stack) — stateless send
        # to the persisted owner chat id.
        try:
            from agntspace.agent.mirror.scope import owner_chat_id
            from agntspace.channels.outbound import send_stateless_buttons

            owner = owner_chat_id("telegram", credential_store=self._creds)
            if not owner:
                return False
            return await send_stateless_buttons(
                "telegram", owner, text, buttons,
                credential_store=self._creds, settings_service=self._settings,
            )
        except Exception:
            log.debug("needs-you: stateless telegram send failed", exc_info=True)
            return False

    def _log(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log("notification", action, summary, details, importance=importance)
        except Exception:
            log.debug("needs-you activity log failed", exc_info=True)
