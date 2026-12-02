"""Confirmation buttons on a channel — encode, parse, apply (A2, 2026-09-02).

A needs-you message on Telegram carries an inline keyboard: Allow once ·
Always allow · Deny. The button's ``callback_data`` names the verb and the
conversation the ask belongs to (a web thread's id, or the channel thread's
``channel-telegram-<chat>`` id), so the poller process can resolve it in the
durable store the web process reads at its next turn.

This module is the transport-free half: ``encode_callback`` /
``parse_callback`` (Telegram caps callback_data at 64 bytes), ``keyboard_for``
(the rows a channel renders), and ``apply_callback`` (the decision, over the
gate — the same ``arm_pending`` / ``void_pending`` / tier setter every other
surface uses, so the activity trail cannot differ by surface). The channel
answers the callback and the caller triggers the follow-up chat turn; an
armed approval still executes only when the LLM re-issues the call.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

CALLBACK_PREFIX = "cf"
CALLBACK_MAX_BYTES = 64  # arch:deterministic — Telegram Bot API limit on callback_data

_VERB_CODES = {"approve": "a", "decline": "x", "approve_always": "w"}  # arch:deterministic — wire-format codes for a 64-byte callback payload, not a policy
_CODE_VERBS = {v: k for k, v in _VERB_CODES.items()}


def encode_callback(verb: str, conversation_id: str) -> str:
    """``cf:<code>:<conversation_id>``. Raises ValueError for an unknown verb
    or a payload Telegram would reject."""
    code = _VERB_CODES.get(verb)
    if code is None:
        raise ValueError(f"unknown verb {verb!r}")
    data = f"{CALLBACK_PREFIX}:{code}:{conversation_id}"
    if len(data.encode("utf-8")) > CALLBACK_MAX_BYTES:
        raise ValueError("callback_data exceeds Telegram's 64-byte limit")
    return data


def parse_callback(data: str) -> tuple[str, str] | None:
    """``(verb, conversation_id)`` for one of ours, else None (foreign data,
    an old bot version, a stray press)."""
    if not isinstance(data, str):
        return None
    parts = data.split(":", 2)
    if len(parts) != 3 or parts[0] != CALLBACK_PREFIX:
        return None
    verb = _CODE_VERBS.get(parts[1])
    if verb is None or not parts[2]:
        return None
    return verb, parts[2]


def keyboard_for(conversation_id: str, *, always_allowed: bool, labels: dict[str, str]) -> list[list[dict[str, str]]]:
    """Inline-keyboard rows: one row of two or three buttons. ``labels`` are
    the translated captions (``allow_once`` / ``allow_always`` / ``deny``)."""
    row = [{"text": labels.get("allow_once", "Allow once"), "callback_data": encode_callback("approve", conversation_id)}]
    if always_allowed:
        row.append({"text": labels.get("allow_always", "Always allow"),
                    "callback_data": encode_callback("approve_always", conversation_id)})
    row.append({"text": labels.get("deny", "Deny"), "callback_data": encode_callback("decline", conversation_id)})
    return [row]


async def apply_callback(
    gate: Any,
    verb: str,
    conversation_id: str,
    *,
    tier_setter: Callable[[str], Awaitable[dict]] | None = None,
    contract: Any = None,
    via: str = "telegram",
) -> dict[str, Any]:
    """Resolve a button press against the gate. Returns
    ``{outcome, affected, tier_changes, needs_turn}`` where ``outcome`` is one
    of ``armed`` / ``declined`` / ``nothing_pending`` /
    ``not_always_allowable`` / ``contract_blocked`` / ``unavailable`` and
    ``needs_turn`` says the caller must run a chat turn so the LLM re-issues
    the armed call."""
    if gate is None:
        return {"outcome": "unavailable", "affected": [], "tier_changes": [], "needs_turn": False}
    try:
        await gate.hydrate(conversation_id)
    except Exception:
        pass
    if verb == "decline":
        voided = gate.void_pending(conversation_id, via=via)
        return {"outcome": "declined" if voided else "nothing_pending",
                "affected": [p.as_dict() for p in voided], "tier_changes": [], "needs_turn": False}
    if verb == "approve":
        armed = gate.arm_pending(conversation_id, via=via)
        return {"outcome": "armed" if armed else "nothing_pending",
                "affected": [p.as_dict() for p in armed], "tier_changes": [], "needs_turn": bool(armed)}
    if verb == "approve_always":
        eligible = [p for p in gate.awaiting(conversation_id) if gate.can_always_allow(p)]
        if not eligible:
            outcome = "nothing_pending" if not gate.awaiting(conversation_id) else "not_always_allowable"
            return {"outcome": outcome, "affected": [], "tier_changes": [], "needs_turn": False}
        if contract is not None:
            try:
                if not contract.check("modify_contract").allowed:
                    return {"outcome": "contract_blocked", "affected": [], "tier_changes": [], "needs_turn": False}
            except Exception:
                return {"outcome": "contract_blocked", "affected": [], "tier_changes": [], "needs_turn": False}
        if tier_setter is None:
            return {"outcome": "unavailable", "affected": [], "tier_changes": [], "needs_turn": False}
        changes = [await tier_setter(p.contract_action) for p in eligible]
        armed = gate.arm_pending(conversation_id, via=f"{via}_always", actions=[p.contract_action for p in eligible])
        return {"outcome": "armed" if armed else "nothing_pending",
                "affected": [p.as_dict() for p in armed], "tier_changes": changes, "needs_turn": bool(armed)}
    return {"outcome": "unavailable", "affected": [], "tier_changes": [], "needs_turn": False}
