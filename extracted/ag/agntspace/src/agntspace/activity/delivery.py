"""Outbound delivery to the user — the ONE path agent-initiated messages take.

Until Calendar v2 (2026-07-27) this logic lived inside
``ProactiveOutreach._dispatch_outreach``: the channel-preference walk, the
owner-chat-id lookup, the per-outcome activity events. Nothing else could
reach the user without copying it, and the reminder dispatcher needed exactly
the same thing. Copying it would have produced two channel walks that drift —
one of them eventually stops matching the other's idea of "connected".

So it lives here, and both callers use it (Rule 25 shared-path corollary).

**Quiet hours are enforced here, not at the call site.** Every outbound path
must respect them by default, and a policy that has to be remembered at each
call site is a policy that will be forgotten at one of them. Callers opt OUT
explicitly for genuinely time-critical messages (``respect_quiet_hours=False``),
which is visible in the diff.

The config substrate is ``_meta/scheduling/config/quiet_hours.yaml`` — a file
``infra/scheduling.py`` has referenced in its docstring since it was written
while the file did not exist. Calendar v2 materialized it.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

log = logging.getLogger(__name__)

# Channel preference order. Deterministic infrastructure: it mirrors which
# adapters implement the two-arg ``send_message(chat_id, text)`` contract, not
# a user preference — a user who prefers Telegram simply connects Telegram.
_CHANNEL_ORDER = ("whatsapp", "telegram", "discord", "slack", "matrix", "signal")  # arch:deterministic — adapter capability order

# Used only when the skill config is unreadable. Deliberately PERMISSIVE
# (disabled): silently withholding a reminder the user asked for is worse than
# delivering one at an awkward hour, and a missing config file must not be an
# invisible mute switch.
_FALLBACK_QUIET = {"enabled": False, "start": "", "end": ""}  # arch:deterministic — degraded-mode floor


def load_quiet_hours(skill_loader: Any) -> dict:
    """Read ``_meta/scheduling/config/quiet_hours.yaml`` (Rule 12).

    Fails open to "no quiet hours" — see ``_FALLBACK_QUIET``.
    """
    if skill_loader is None:
        return dict(_FALLBACK_QUIET)
    try:
        cfg = skill_loader.load_skill_config_file("scheduling", "quiet_hours.yaml")
        if isinstance(cfg, dict) and cfg:
            return cfg
    except Exception:  # noqa: BLE001 — a config read must never block delivery
        log.debug("quiet_hours.yaml unreadable; treating as disabled", exc_info=True)
    return dict(_FALLBACK_QUIET)


def _parse_hhmm(value: str) -> tuple[int, int] | None:
    try:
        hh, mm = str(value).strip().split(":")
        h, m = int(hh), int(mm)
    except (TypeError, ValueError):
        return None
    if not (0 <= h <= 23 and 0 <= m <= 59):
        return None
    return h, m


def is_quiet_now(cfg: dict, *, now: datetime | None = None) -> bool:
    """True when the user's LOCAL wall clock is inside the quiet window.

    Windows may cross midnight (``22:00`` → ``07:00``), which is the common
    case and the reason this isn't a simple ``start <= t < end``.
    """
    if not isinstance(cfg, dict) or not cfg.get("enabled"):
        return False
    start = _parse_hhmm(cfg.get("start") or "")
    end = _parse_hhmm(cfg.get("end") or "")
    if start is None or end is None:
        return False
    if now is None:
        from agntspace.infra.timezone import now_local

        now = now_local()
    minutes = now.hour * 60 + now.minute
    s = start[0] * 60 + start[1]
    e = end[0] * 60 + end[1]
    if s == e:
        return False
    if s < e:
        return s <= minutes < e
    # Crosses midnight: quiet from `start` to end-of-day, then to `end`.
    return minutes >= s or minutes < e


async def deliver_to_user(
    channels: Any,
    message: str,
    *,
    purpose: str,
    activity: Any = None,
    quiet_hours: dict | None = None,
    respect_quiet_hours: bool = True,
    channel_hint: str = "",
    now: datetime | None = None,
) -> dict:
    """Send ``message`` to the user through the best available channel.

    Returns ``{status, channel, attempted, purpose, timestamp}`` where status
    is one of:

    - ``sent``     — a channel accepted it; ``channel`` names which.
    - ``deferred`` — inside quiet hours; NOT sent, and NOT an error. The
      caller is expected to try again later, so it must not treat this as
      delivered or consume a cooldown.
    - ``queued``   — no channel could take it (none connected, none knows the
      owner chat id, or every send failed). The message did not reach the
      user; the caller surfaces it another way (briefing, UI).

    Never raises. A delivery path that throws would take its caller — a
    heartbeat tick or a dispatcher loop — down with it.
    """
    result: dict[str, Any] = {
        "purpose": purpose,
        "channel": None,
        "attempted": [],
        "timestamp": (now or datetime.now(UTC)).isoformat(),
    }

    cfg = quiet_hours or {}
    if respect_quiet_hours and is_quiet_now(cfg, now=None) and not _pierces(cfg, purpose):
        result["status"] = "deferred"
        result["reason"] = "quiet_hours"
        log.debug("delivery deferred (quiet hours): %s", purpose)
        return result

    if channels is None or not hasattr(channels, "get_channel"):
        result["status"] = "queued"
        result["reason"] = "no_channel_manager"
        return result

    # A hinted channel is tried FIRST but is not exclusive — a hint that is
    # disconnected must not silently swallow the message.
    order = list(_CHANNEL_ORDER)
    hint = (channel_hint or "").strip().lower()
    if hint in order:
        order.remove(hint)
        order.insert(0, hint)

    attempted: list[str] = []
    for ch_name in order:
        try:
            channel = channels.get_channel(ch_name)
        except Exception:  # noqa: BLE001 — a broken manager is not this path's problem
            continue
        if channel is None or not getattr(channel, "is_connected", False):
            continue
        # The per-channel owner chat id, learned this boot (the same
        # convention ChannelManager.broadcast uses).
        chat_id = getattr(channel, "_chat_id", None) or ""
        if not chat_id:
            log.debug(
                "delivery: %s connected but owner chat id unknown this boot; skipping",
                ch_name,
            )
            continue
        attempted.append(ch_name)
        try:
            await channel.send_message(chat_id, message)
            result["status"] = "sent"
            result["channel"] = ch_name
            result["attempted"] = attempted
            _log(activity, "delivery_sent", f"Delivered via {ch_name} ({purpose})",
                 {"purpose": purpose, "channel": ch_name}, "low")
            return result
        except Exception:  # noqa: BLE001 — try the next channel
            log.warning("delivery via %s failed (%s)", ch_name, purpose, exc_info=True)

    result["status"] = "queued"
    result["attempted"] = attempted
    if attempted:
        # Connected channels existed and every send failed — a delivery
        # incident, not a quiet queue (never fail silently on the last leg).
        _log(
            activity, "delivery_failed",
            f"Could not deliver ({purpose}) via {', '.join(attempted)}",
            {"purpose": purpose, "attempted": attempted}, "high",
        )
    return result


def _pierces(cfg: dict, purpose: str) -> bool:
    """True when this message purpose is allowed through quiet hours.

    The exception list lives in the YAML, not in code, so adding one is a
    config edit a user can make and review — not a branch someone has to
    remember to write at a new call site.
    """
    if not isinstance(cfg, dict):
        return False
    allowed = cfg.get("pierce_quiet_hours") or []
    if not isinstance(allowed, list):
        return False
    return (purpose or "").strip() in {str(x).strip() for x in allowed}


def _log(activity: Any, action: str, summary: str, details: dict, importance: str) -> None:
    if activity is None:
        return
    try:
        activity.log("system", action, summary, details, importance=importance)
    except Exception:  # noqa: BLE001 — logging is never load-bearing
        log.debug("delivery activity log failed", exc_info=True)
