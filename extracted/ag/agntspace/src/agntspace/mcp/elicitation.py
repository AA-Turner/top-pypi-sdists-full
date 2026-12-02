"""MCP elicitation broker — mid-tool-call user confirmation (Hermes borrow #4).

External MCP servers can request user input DURING a tool call
(``elicitation/create`` — payment confirmations, OAuth consent, form
fills). Before this module, AgntSpace constructed ``ClientSession``
without an elicitation callback, so any server that elicited hit the
SDK's default and the whole class of OAuth/payment MCP servers was
unusable.

The broker routes each request to the surface that owns the session:
the calling chat turn's conversation (via the chat-socket registry's
``elicitation_request`` WS frame — the tool call runs inside the turn,
so ``current_conversation_id()`` is live), then WAITS on a future the
user resolves through ``POST /api/mcp/elicitations/{id}/respond``
(chat inline bar or CLI). No surface, no user, or timeout → the answer
is a clean **decline** — fail-closed, never auto-accept, and the MCP
call gets a well-formed ElicitResult instead of hanging.

Every request + resolution emits high-importance activity events
(Rule 13/15d — a server asking the user something mid-call is never
silent) and the pending set is listable (Rule 20 shape).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

log = logging.getLogger(__name__)

# How long a mid-call elicitation waits for the user before declining.
# Protocol wait bound, not strategy: longer than this and the CALLING
# tool's own timeout budget is usually exhausted anyway.
_RESPONSE_TIMEOUT_SECONDS = 120.0  # arch:deterministic — bounded by typical tool-call timeout budgets


class ElicitationBroker:
    """Pending-elicitation registry + surface router."""

    def __init__(self, *, ws_push: Any = None, activity: Any = None) -> None:
        self._ws_push = ws_push
        self._activity = activity
        self._pending: dict[str, dict] = {}
        self._futures: dict[str, asyncio.Future] = {}

    # ── called by the MCP client callback (inside the tool call) ─────

    async def handle(self, server_name: str, params: Any) -> dict:
        """Route one elicitation request to the user; return the verdict.

        Returns ``{"action": "accept"|"decline"|"cancel", "content": ...}``
        — the caller shapes it into the SDK's ElicitResult. Fail-closed:
        every failure path is a decline.
        """
        request_id = f"el-{uuid.uuid4().hex[:10]}"
        message = str(getattr(params, "message", "") or "")
        schema = getattr(params, "requestedSchema", None)
        url = str(getattr(params, "url", "") or "")
        try:
            from agntspace.agent.agent import current_conversation_id
            conversation_id = current_conversation_id()
        except Exception:
            conversation_id = ""

        entry = {
            "id": request_id,
            "server": server_name,
            "message": message,
            "url": url,
            "schema": schema if isinstance(schema, dict) else None,
            "conversation_id": conversation_id,
            "created_at": datetime.now(UTC).isoformat(),
        }
        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self._pending[request_id] = entry
        self._futures[request_id] = future

        self._log(
            "mcp_elicitation_requested",
            f"MCP server '{server_name}' asks: {message[:120]}",
            {**entry, "schema": bool(schema)}, importance="high",
        )

        pushed = 0
        if self._ws_push is not None and conversation_id:
            with contextlib.suppress(Exception):
                pushed = await self._ws_push(conversation_id, {
                    "type": "elicitation_request",
                    "request_id": request_id,
                    "server": server_name,
                    "message": message,
                    "url": url,
                    "schema": entry["schema"],
                })
        if not pushed:
            log.info(
                "MCP elicitation %s has no live chat surface; respond via "
                "POST /api/mcp/elicitations/%s/respond or it declines in %ss",
                request_id, request_id, int(_RESPONSE_TIMEOUT_SECONDS),
            )

        try:
            result = await asyncio.wait_for(future, timeout=_RESPONSE_TIMEOUT_SECONDS)
        except TimeoutError:
            result = {"action": "decline", "content": None,
                      "reason": "timed out waiting for the user"}
        except asyncio.CancelledError:
            self._pending.pop(request_id, None)
            self._futures.pop(request_id, None)
            raise
        finally:
            self._pending.pop(request_id, None)
            self._futures.pop(request_id, None)

        self._log(
            f"mcp_elicitation_{result.get('action', 'decline')}",
            f"MCP elicitation from '{server_name}' -> {result.get('action')}",
            {"id": request_id, "server": server_name,
             "reason": result.get("reason", "")}, importance="medium",
        )
        return result

    # ── called by the user surface (route / CLI) ─────────────────────

    def respond(self, request_id: str, action: str, content: dict | None = None) -> bool:
        """Resolve a pending elicitation. Returns False when unknown/expired."""
        if action not in ("accept", "decline", "cancel"):
            return False
        future = self._futures.get(request_id)
        if future is None or future.done():
            return False
        future.set_result({"action": action, "content": content, "reason": "user"})
        return True

    def list_pending(self) -> dict:
        """Rule-20 shape; the pending set is bounded by in-flight tool calls."""
        items = list(self._pending.values())
        return {"items": items, "total": len(items), "has_more": False}

    def _log(self, action: str, summary: str, details: dict, *, importance: str) -> None:
        if self._activity is None:
            return
        with contextlib.suppress(Exception):
            self._activity.log(category="system", action=action, summary=summary,
                               details=details, importance=importance)
