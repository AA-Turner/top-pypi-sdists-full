"""Proactive Outreach — agent-initiated contact when it notices something important.

The agent doesn't just wait for the user to come to it. When silence detection,
behavior analysis, or important events trigger an outreach, this service dispatches
a message through the user's preferred channel.

Contract-gated: requires `proactive_outreach` action (default: confirm).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agntspace.activity.logger import ActivityLogger
    from agntspace.security.contract import ContractEnforcer

log = logging.getLogger(__name__)


# Phase 4 (Rule 12) migration: outreach trigger config previously
# hardcoded as the ``_OUTREACH_TRIGGERS`` dict at module level. Now
# loaded from defaults/skills/core/proactive-outreach/config/triggers.yaml
# at server startup via ``set_outreach_triggers(...)`` from main.py.
# Same module-level dataclass + setter pattern as chunked_extract.py
# and trust/service.py.

# Documented degraded-mode defaults that mirror the pre-Phase-4
# hardcoded values exactly. Used only when the YAML is missing.
_FALLBACK_TRIGGERS = {  # arch:deterministic -- degraded-mode mirror of triggers.yaml; only consulted when the skill loader / YAML is unavailable, see Phase 4 migration docstring
    "silence_checkin": {
        "description": "User has been quiet for an extended period",
        "cooldown_hours": 48,
    },
    "system_alert": {
        "description": "AgntSpace itself is broken in a way the user must fix (stuck worker, stalled queue)",
        "cooldown_hours": 0,
        "actions": ["work_queue_stalled", "process_wedged"],
        "max_age_minutes": 120,
    },
    "important_event": {
        "description": "Something happened the user should know about",
        "cooldown_hours": 4,
    },
    "goal_stall": {
        "description": "A goal has stalled without activity",
        "cooldown_hours": 168,
    },
    "weekly_nudge": {
        "description": "Gentle weekly relationship maintenance",
        "cooldown_hours": 168,
    },
    "reviews_aging": {
        "description": "Pending reviews (proposals / receipt drafts) have sat unattended past the age threshold",
        "cooldown_hours": 72,
        "stale_after_days": 5,
        "min_items": 3,
    },
}


_OUTREACH_TRIGGERS_LIVE: dict = dict(_FALLBACK_TRIGGERS)  # arch:deterministic -- mutable runtime state populated from the proactive-outreach skill at startup; values come from triggers.yaml, see Phase 4 migration docstring


def set_outreach_triggers(cfg: dict | None) -> None:
    """Install outreach trigger config from the proactive-outreach skill.

    Called once at server startup from main.py after the SkillLoader
    has loaded triggers.yaml. The YAML's ``triggers`` block is a dict
    of ``{trigger_name: {description, cooldown_hours}}``. Empty/missing
    config keeps the pre-Phase-4 fallback so degraded mode is exact
    behavior parity.
    """
    global _OUTREACH_TRIGGERS_LIVE
    if not cfg or not isinstance(cfg, dict):
        return
    triggers_block = cfg.get("triggers")
    if not isinstance(triggers_block, dict):
        return
    new_state: dict = dict(_FALLBACK_TRIGGERS)
    for name, defn in triggers_block.items():
        if not isinstance(defn, dict):
            continue
        # H3: preserve trigger-specific extra keys (thresholds like
        # reviews_aging's stale_after_days/min_items) — the old normalizer
        # silently dropped everything but description/cooldown_hours.
        entry = dict(defn)
        entry["description"] = str(defn.get("description", ""))
        entry["cooldown_hours"] = int(defn.get("cooldown_hours", 24))
        new_state[str(name)] = entry
    _OUTREACH_TRIGGERS_LIVE = new_state
    log.info(
        "Outreach triggers loaded: %s",
        {k: v.get("cooldown_hours") for k, v in _OUTREACH_TRIGGERS_LIVE.items()},
    )


def get_outreach_triggers() -> dict:
    """Return the current trigger config (used by tests + diagnostics)."""
    return _OUTREACH_TRIGGERS_LIVE


class ProactiveOutreach:
    """Decides when and how to reach out to the user proactively."""

    def __init__(
        self,
        activity: ActivityLogger | None = None,
        contract: ContractEnforcer | None = None,
        channel_manager: object | None = None,
        vault_dir: Path | None = None,
        coach: object | None = None,
        skill_loader: object | None = None,
    ) -> None:
        self._activity = activity
        self._contract = contract
        self._channels = channel_manager
        self._vault_dir = vault_dir
        # Quiet-hours policy source (Calendar v2, 2026-07-27). An explicit
        # constructor param rather than a getattr-with-default: an absent
        # loader silently disables quiet hours, and a mute switch that fails
        # open without saying so is exactly the "wired but inert" shape.
        self._skill_loader = skill_loader
        # H1: CoachService — its detect_stalls() is the goal_stall signal. Was
        # fed to the briefing + insights but never to outreach, so the
        # goal_stall trigger (config + cooldown existed) had no firing code.
        self._coach = coach
        self._last_outreach: dict[str, str] = self._load_cooldown_state()

    async def check_and_reach_out(self, agent: object | None = None) -> dict | None:
        """Check if proactive outreach is warranted and dispatch if so.

        Called by the heartbeat (every 15 minutes). Returns outreach details
        if one was sent, None otherwise.

        Wrapped in a ``outreach-*`` correlation scope (Rule #17 Tier A)
        so every decision, channel send, and activity event produced by
        this outreach attempt shares one causal chain id, distinguishable
        from heartbeat-*, channel-*, and watcher-* chains.

        Args:
            agent: The main Agent instance, used to generate the outreach message.
        """
        if not self._activity:
            return None

        # Contract gate
        if self._contract:
            result = self._contract.check("proactive_outreach")
            if not result.allowed:
                return None

        from agntspace.activity.decisions import (
            correlation_scope,
            new_correlation_id,
        )

        now = datetime.now(UTC)
        with correlation_scope(new_correlation_id("outreach")):
            # D2: this runs in the SCHEDULER process; the silence timestamps +
            # high-importance events were written by the WEB process, so refresh
            # this logger's in-memory copies from the shared store first — else
            # silence detection + important_event never see the user's activity.
            if hasattr(self._activity, "load_activity_state"):
                try:
                    await self._activity.load_activity_state()
                except Exception:  # noqa: BLE001 — never break outreach on a store read
                    pass

            # System alerts first (2026-11-23). A stalled work queue fired its
            # alert at 17:30 and sat behind the 4-hour important_event cooldown
            # a routine heads-up had started at 17:01, so it would not have
            # reached the user until 21:01. These events go out on their own
            # trigger, watermark and cooldown; the detector's realert window
            # already keeps a persistent fault from repeating every tick.
            alert = await self._check_system_alerts(now, agent)
            if alert is not None:
                return alert

            # Check silence
            silence = self._activity.get_silence_status()
            if "no_activity_72h" in silence.get("flags", []):
                if self._cooldown_ok("silence_checkin", now):
                    from agntspace.infra.i18n import t
                    return await self._dispatch_outreach(
                        "silence_checkin",
                        t("outreach.silence_checkin"),
                        agent=agent,
                    )

            # Check high-importance events the user might not have seen. Prefer
            # the shared store (cross-process) so events logged by the web/worker
            # processes are visible here; fall back to the in-memory buffer.
            #
            # Watermark discipline (2026-08-13): only events NEWER than the
            # last successfully-delivered heads-up count. Without this, the
            # trigger re-fired at every cooldown expiry all day on the SAME
            # events — 5-6 near-identical "Heads up" messages per day, every
            # one quoting whatever the latest 3 raw summaries happened to be
            # (measured: 88% finance noise). The watermark advances ONLY on a
            # confirmed send, same discipline as the cooldown.
            digest_cfg = _OUTREACH_TRIGGERS_LIVE.get("important_event", {}).get("digest", {})
            if not isinstance(digest_cfg, dict):
                digest_cfg = {}
            max_events = int(digest_cfg.get("max_events", 50) or 50)
            watermark = str(self._last_outreach.get("important_event_watermark", ""))
            if hasattr(self._activity, "get_high_importance_events_stored"):
                high_events = await self._activity.get_high_importance_events_stored(
                    limit=max_events, since_ts=watermark,
                )
            else:
                high_events = [
                    e for e in self._activity.get_high_importance_events()
                    if not watermark or e.timestamp > watermark
                ]
            # System alerts have their own path above; sending them again in
            # the routine digest would repeat a message the user already has.
            alert_actions = self._system_alert_actions()
            high_events = [
                e for e in high_events
                if (getattr(e, "action", "") or "") not in alert_actions
            ]
            if high_events and self._cooldown_ok("important_event", now):
                message = self._compose_event_digest(high_events, digest_cfg)
                result = await self._dispatch_outreach(
                    "important_event", message, agent=agent,
                )
                if result.get("status") == "sent":
                    newest = max((e.timestamp or "") for e in high_events)
                    if newest:
                        self._last_outreach["important_event_watermark"] = newest
                        self._save_cooldown_state()
                return result

            # H1: check for stalled goals — the goal_stall trigger existed in
            # config (168h cooldown) but had no firing code. detect_stalls()
            # already carries a ready-made per-goal nudge string.
            if self._coach is not None and self._cooldown_ok("goal_stall", now):
                try:
                    stalls = self._coach.detect_stalls()
                except Exception:  # noqa: BLE001 — coach failure must not break outreach
                    stalls = []
                if stalls:
                    nudges = [s.get("nudge", "") for s in stalls[:3] if s.get("nudge")]
                    msg = " ".join(nudges) if nudges else (
                        f"{len(stalls)} of your goals have stalled — want to plan a next step?"
                    )
                    return await self._dispatch_outreach("goal_stall", msg, agent=agent)

            # H3: pending reviews aging out. Reads the SAME snapshot the
            # morning briefing renders (build_pending_reviews_snapshot,
            # injected from main.py) so the nag and the briefing can never
            # quote different numbers. Fires only when something has waited
            # past stale_after_days AND enough items are pending.
            provider = getattr(self, "_pending_reviews_provider", None)
            if provider is not None and self._cooldown_ok("reviews_aging", now):
                cfg = _OUTREACH_TRIGGERS_LIVE.get("reviews_aging", {})
                stale_after = int(cfg.get("stale_after_days", 5) or 5)
                min_items = int(cfg.get("min_items", 3) or 3)
                try:
                    snap = await provider() or {}
                except Exception:  # noqa: BLE001 — snapshot failure must not break outreach
                    snap = {}
                ages = [
                    a for a in (
                        snap.get("proposals_oldest_days"),
                        snap.get("drafts_oldest_days"),
                    ) if isinstance(a, int)
                ]
                total_waiting = int(snap.get("proposals_total") or 0) + int(
                    snap.get("drafts_pending") or 0
                )
                if ages and max(ages) >= stale_after and total_waiting >= min_items:
                    parts = []
                    p_total = int(snap.get("proposals_total") or 0)
                    if p_total:
                        p_line = f"{p_total} proposal(s)"
                        if isinstance(snap.get("proposals_oldest_days"), int):
                            p_line += f" (oldest {snap['proposals_oldest_days']}d)"
                        parts.append(p_line)
                    d_total = int(snap.get("drafts_pending") or 0)
                    if d_total:
                        d_line = f"{d_total} receipt draft(s)"
                        if isinstance(snap.get("drafts_oldest_days"), int):
                            d_line += f" (oldest {snap['drafts_oldest_days']}d)"
                        parts.append(d_line)
                    msg = (
                        "Some reviews have been waiting a while: "
                        + " and ".join(parts)
                        + ". Want to clear a few? They're on /proposals and /finance."
                    )
                    return await self._dispatch_outreach("reviews_aging", msg, agent=agent)

            return None

    # ── System alerts ────────────────────────────────────────────

    @staticmethod
    def _system_alert_actions() -> frozenset[str]:
        """Activity actions that count as system alerts (triggers.yaml)."""
        cfg = _OUTREACH_TRIGGERS_LIVE.get("system_alert") or {}
        actions = cfg.get("actions") if isinstance(cfg, dict) else None
        if not isinstance(actions, list):
            return frozenset()
        return frozenset(str(a) for a in actions if a)

    async def _check_system_alerts(
        self, now: datetime, agent: object | None,
    ) -> dict | None:
        """Send new system-alert events at once, apart from the digest.

        Returns the dispatch result when a send was attempted, else None.
        The watermark advances only on a confirmed send, so a failed or
        quiet-hours-deferred alert is retried on the next heartbeat.
        """
        actions = self._system_alert_actions()
        if not actions or not self._cooldown_ok("system_alert", now):
            return None
        watermark = str(self._last_outreach.get("system_alert_watermark", ""))
        if hasattr(self._activity, "get_high_importance_events_stored"):
            events = await self._activity.get_high_importance_events_stored(
                limit=50, since_ts=watermark,
            )
        else:
            events = [
                e for e in self._activity.get_high_importance_events()
                if not watermark or e.timestamp > watermark
            ]
        cfg = _OUTREACH_TRIGGERS_LIVE.get("system_alert") or {}
        try:
            max_age_s = float(cfg.get("max_age_minutes", 120)) * 60
        except (TypeError, ValueError):
            max_age_s = 120 * 60.0

        def _recent(e: object) -> bool:
            # An alert older than the window describes a fault that has had
            # time to clear (or was already seen); after an upgrade, with no
            # watermark yet, this is what keeps old alerts from being sent.
            raw = getattr(e, "timestamp", "") or ""
            try:
                ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            except ValueError:
                return False
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=UTC)
            return (now - ts).total_seconds() <= max_age_s

        events = [
            e for e in events
            if (getattr(e, "action", "") or "") in actions and _recent(e)
        ]
        if not events:
            return None

        from agntspace.infra.i18n import t

        # Newest first; one line per distinct summary.
        events.sort(key=lambda e: getattr(e, "timestamp", "") or "", reverse=True)
        lines: list[str] = []
        for e in events:
            summary = getattr(e, "summary", "") or ""
            line = f"• {summary}"
            if summary and line not in lines:
                lines.append(line)
        message = "\n".join([t("outreach.system_alert"), *lines])
        result = await self._dispatch_outreach("system_alert", message, agent=agent)
        if result.get("status") == "sent":
            newest = max((getattr(e, "timestamp", "") or "") for e in events)
            if newest:
                self._last_outreach["system_alert_watermark"] = newest
                self._save_cooldown_state()
        return result

    # ── Heads-up digest composition ──────────────────────────────

    def _compose_event_digest(self, events: list, digest_cfg: dict) -> str:
        """Compose the heads-up as one line per (category, action) GROUP.

        The pre-2026-08-13 message dumped the raw summaries of the 3 most
        recent high events — with 88% of the high stream coming from two
        finance actions, every heads-up read as finance noise and anything
        else (a quarantined ingest, a dead skill dispatch) was crowded out.
        Grouping gives each distinct kind of event exactly one line with a
        count and the latest example, so one chatty producer can never
        occupy the whole message.

        Knobs (``digest:`` under ``important_event`` in triggers.yaml —
        Rule 12): ``max_groups``, ``summary_max_chars``, ``max_events``.
        Group labels derive from the action identifier (ASCII technical
        slug, underscores → spaces); the surrounding text is i18n'd.
        """
        from agntspace.infra.i18n import t

        max_groups = int(digest_cfg.get("max_groups", 5) or 5)
        summary_max = int(digest_cfg.get("summary_max_chars", 110) or 110)

        groups: dict[tuple[str, str], dict] = {}
        for e in events:
            key = (getattr(e, "category", "") or "", getattr(e, "action", "") or "")
            g = groups.setdefault(key, {"count": 0, "summary": "", "ts": ""})
            g["count"] += 1
            ts = getattr(e, "timestamp", "") or ""
            if ts >= g["ts"]:
                g["ts"] = ts
                g["summary"] = getattr(e, "summary", "") or ""

        # Most recent first, then most frequent first (stable two-stage sort).
        ordered = sorted(groups.items(), key=lambda kv: kv[1]["ts"], reverse=True)
        ordered = sorted(ordered, key=lambda kv: kv[1]["count"], reverse=True)

        lines: list[str] = []
        for (_category, action), g in ordered[:max_groups]:
            label = action.replace("_", " ")
            summary = g["summary"]
            if len(summary) > summary_max:
                summary = summary[: summary_max - 1].rstrip() + "…"
            if g["count"] > 1:
                lines.append(f"• {label} ×{g['count']} — {summary}")
            else:
                lines.append(f"• {label} — {summary}")

        parts = [t("outreach.important_event_digest", count=str(len(events)))]
        parts.extend(lines)
        overflow = len(groups) - len(lines)
        if overflow > 0:
            parts.append(t("outreach.important_event_more", count=str(overflow)))
        return "\n".join(parts)

    # ── Cooldown state persistence ───────────────────────────────

    @property
    def _cooldown_path(self) -> Path | None:
        if self._vault_dir:
            return Path(self._vault_dir) / ".outreach-cooldown.json"
        return None

    def _load_cooldown_state(self) -> dict[str, str]:
        """Load persisted cooldown state from disk."""
        try:
            p = self._cooldown_path
            if p and p.exists():
                return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            log.debug("Could not load outreach cooldown state, starting fresh")
        return {}

    def _save_cooldown_state(self) -> None:
        """Persist cooldown state so restarts don't violate cooldown windows."""
        try:
            p = self._cooldown_path
            if p:
                p.write_text(json.dumps(self._last_outreach), encoding="utf-8")
        except Exception:
            log.debug("Could not save outreach cooldown state", exc_info=True)

    def _cooldown_ok(self, trigger_type: str, now: datetime) -> bool:
        """Check if enough time has passed since the last outreach of this type."""
        last = self._last_outreach.get(trigger_type)
        if not last:
            return True
        try:
            last_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=UTC)
            hours = (now - last_dt).total_seconds() / 3600
            cooldown = _OUTREACH_TRIGGERS_LIVE.get(trigger_type, {}).get("cooldown_hours", 24)
            return hours >= cooldown
        except Exception:
            return True

    async def _dispatch_outreach(
        self,
        trigger_type: str,
        message: str,
        agent: object | None = None,
    ) -> dict:
        """Send an outreach message through the best available channel.

        Cooldown discipline (2026-07-05 fix): the per-trigger cooldown is set
        ONLY after a CONFIRMED successful channel send (see the success branch
        below), never up-front. A failed or blocked delivery must NOT consume
        the cooldown — otherwise one undelivered alert silences every follow-up
        for the whole window. That is exactly how the quarantined-receipt
        alerts got muted: this cycle ran while the provider was rate-limited,
        set the cooldown, delivered nothing, and suppressed the rest. The
        per-outcome activity events below (outreach_sent / outreach_send_failed)
        replace the old pre-dispatch "attempting" log so a retry loop can't
        spam the feed. ``message`` is a template string (no LLM call), so the
        critical-alert path survives a provider outage.
        """
        # Try to dispatch via connected channel (WhatsApp preferred, then
        # others). Real ChannelManager API is get_channel(name) + the
        # channel's is_connected — the old get_connected() call named a
        # method NO manager defines and the hasattr guard silenced it, so
        # this path had NEVER sent a message (2026-07-02 parity audit;
        # confirmed live twice). Target = the per-channel owner chat id
        # (channel._chat_id — the same convention ChannelManager.broadcast
        # uses); channels that haven't learned their owner this boot are
        # skipped. Sends are two-arg (chat_id, text) — every adapter
        # requires both.
        # The channel walk lives in activity/delivery.py (Calendar v2,
        # 2026-07-27) — the reminder dispatcher needs the identical behaviour,
        # and two copies of "which channel is connected and who is the owner"
        # would drift. Quiet hours are enforced inside deliver_to_user, so an
        # outreach nudge can no longer arrive at 03:00.
        from agntspace.activity.delivery import deliver_to_user, load_quiet_hours

        delivery = await deliver_to_user(
            self._channels,
            message,
            purpose=f"outreach-{trigger_type}",
            activity=self._activity,
            quiet_hours=load_quiet_hours(self._skill_loader),
        )
        dispatched_via = delivery.get("channel")
        attempted = delivery.get("attempted") or []

        result = {
            "trigger": trigger_type,
            "message": message,
            "dispatched_via": dispatched_via,
            "timestamp": delivery.get("timestamp") or datetime.now(UTC).isoformat(),
        }

        if delivery.get("status") == "deferred":
            # Quiet hours. NOT a failure and NOT a delivery — deliberately
            # leaves the cooldown unset so the next heartbeat retries once the
            # window opens, the same discipline the failure paths below use.
            log.info("Proactive outreach held for quiet hours: %s", trigger_type)
            result["status"] = "deferred"
            result["reason"] = "quiet_hours"
            return result

        if not dispatched_via:
            log.info("Proactive outreach queued (no channel available): %s", trigger_type)
            result["status"] = "queued"  # will show in next briefing instead
            if attempted and self._activity:
                # Connected channels existed but every send failed — that's
                # a delivery incident, not a quiet queue (Rule 15d: never
                # fail silently on the last leg).
                self._activity.log(
                    "system", "outreach_send_failed",
                    f"Proactive outreach could not be delivered via {', '.join(attempted)}",
                    {"trigger": trigger_type, "attempted": attempted},
                    importance="high",
                )
        else:
            # Confirmed delivery — NOW start the cooldown so we don't nag
            # again for the window. The failure paths above deliberately leave
            # it unset so the next heartbeat retries until the alert lands.
            self._last_outreach[trigger_type] = datetime.now(UTC).isoformat()
            self._save_cooldown_state()
            log.info("Proactive outreach sent via %s: %s", dispatched_via, trigger_type)
            result["status"] = "sent"
            if self._activity:
                self._activity.log(
                    "system", "outreach_sent",
                    f"Proactive outreach delivered via {dispatched_via} ({trigger_type})",
                    {"trigger": trigger_type, "channel": dispatched_via},
                    importance="medium",
                )

        return result
