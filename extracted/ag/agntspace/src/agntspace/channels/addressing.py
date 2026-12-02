"""Channel bot addressing — the STICKY half of "@Name" (A1, 2026-09-02).

A phone has no sidebar to switch threads in, so on a messaging channel a
mention BINDS the channel conversation to that bot until the user writes
"@main" (or an alias from ``_meta/bot-addressing``). The web chat routes one
turn only; that difference is the ``sticky_on_channels`` strategy flag.

Pure function, extracted (like ``classify_is_self``) so the decision is
testable without the lifespan-local ``handle_channel_message`` closure.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from agntspace.text.mentions import AddressingConfig, parse_addressing


@dataclass(frozen=True)
class ChannelBinding:
    """``agent_key`` — the bot that answers THIS turn ("" = main agent).
    ``binding`` — what the conversation is bound to AFTER this turn.
    ``text`` — the text to process (address stripped when one was consumed;
    the original when stripping would leave nothing to say).
    ``changed`` — the persisted binding changed. ``cleared`` — the user
    handed the thread back to the main agent."""

    agent_key: str
    binding: str
    text: str
    changed: bool
    cleared: bool


def resolve_channel_binding(
    current: str,
    text: str,
    roster: Iterable[tuple[str, str]],
    config: AddressingConfig | None = None,
) -> ChannelBinding:
    cfg = config or AddressingConfig()
    current = (current or "").strip()
    addr = parse_addressing(text or "", roster, cfg)
    if addr.clear:
        body = addr.body or text
        return ChannelBinding("", "", body, changed=bool(current), cleared=True)
    if addr.agent_key:
        body = addr.body or text
        if cfg.sticky_on_channels:
            return ChannelBinding(addr.agent_key, addr.agent_key, body,
                                  changed=addr.agent_key != current, cleared=False)
        return ChannelBinding(addr.agent_key, current, body, changed=False, cleared=False)
    return ChannelBinding(current, current, text, changed=False, cleared=False)
