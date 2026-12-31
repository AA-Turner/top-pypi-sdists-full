"""Action-confirmation gate — the implementation of the contract's `confirm` tier.

CONTRACT.md has three verbs: allow / confirm / block. Allow and block have
always been enforced; **confirm had no implementation** — every path either
executed anyway (local mode, orchestrator, HTTP middleware, scoped
background ops), self-confirmed on the LLM's own retry (the ToolExecutor
`_confirmed_tools` turnstile), or dead-ended with a "please confirm" message
nothing could satisfy (the untrusted-content escalation). This module is the
single mechanism all of those paths now share.

How it works (in-band, cross-turn, works on web chat AND channels):

1. A gated tool call (contract confirm-tier, or the untrusted-content
   escalation) calls ``request()`` — the action is recorded as PENDING for
   the current conversation and the tool returns a structured
   ``needs_confirmation`` error instructing the LLM to relay exactly what
   is pending and that replying 'confirm' approves it.
2. On the next chat turn, ``classify_and_update()`` runs against the
   incoming message — but ONLY when that message comes from the principal
   (web chat user, or a paired self-chat channel sender; enveloped/
   untrusted text is never classified). A deterministic multilingual
   phrase match (YAML-driven, Rule 12) arms or voids the pending set.
   The LLM is NOT the judge — a prompt-injected model cannot arm the gate.
3. The LLM re-issues the tool call; ``consume()`` finds the armed record,
   checks its argument digest, marks it spent and lets the call proceed.
   An approval for an exact tool call is single-use even within one turn.
   All pending approvals expire on a TTL.

Threat model: docs/threat-model.md §9.1. The classifier refuses any text
carrying a prompt-guard envelope (external content can never confirm), and
arming happens only in the turn-start handler on raw principal text — there
is no tool and no LLM path that can arm the store.

Strategy (phrase lists, TTL, reply-length cap) lives in
``defaults/skills/_meta/action-confirmation/config/`` per Rule 12; this
module is the deterministic engine.

Persistence (A2, 2026-09-02). The working set is still this process's
dict, but every change is written through to ``pending_confirmations``
in agntspace.db (``security/confirmation_store.py``) and every chat turn
starts by HYDRATING the conversation's rows. That is what lets an
approval pressed on the phone (the Telegram poller runs in another
process of the multiplexed stack) reach the turn that re-issues the
tool, and what keeps an unanswered ask across a restart. Restart
semantics, stated once: rows survive; every read re-validates (expired
rows purge, a consumed approval never revives, an armed row is honoured
only inside its conversation); nothing executes from a hydrated row
without the LLM re-issuing the call in a live turn — the one-shot and
per-turn rules are unchanged. TTLs are wall-clock (``created_at``), not
monotonic, because a monotonic stamp means nothing after a restart.

Two more things this module owns since A2: **Always allow** (the third
verb — eligibility is decided here from ``always_allow_reasons`` +
``never_always_allow`` in confirmation.yaml; the tier write itself is
``security/contract_tiers.py``), and **declines as training data**
(Rule 27 — every Deny is stored with its optional reason and the recent
ones ride the next turn's system note, so the model proposes something
else instead of asking the same thing again).
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_CONFIG_RELATIVE = "_meta/action-confirmation/config/confirmation.yaml"
_AFFIRM_RELATIVE = "_meta/action-confirmation/config/affirmations.yaml"
_REJECT_RELATIVE = "_meta/action-confirmation/config/rejections.yaml"

#: Actions whose approval is bound to the exact card the user saw: it cannot
#: be spent on a different target, and an outstanding card is never silently
#: retargeted. ``delete_transaction`` names one transaction. ``call_mcp_tool``
#: covers every tool on every MCP server (SEC-01, 2026-12-27), so an approval
#: given for one call — a harmless read — must not let the agent run another
#: — a send — in the same turn. The card for an MCP call carries the server,
#: the tool and every argument, so binding to it binds to the literal call.
TARGET_BOUND_ACTIONS = frozenset({"delete_transaction", "call_mcp_tool"})  # arch:deterministic — approval semantics of an action identifier, not tunable strategy

# Fallbacks when the skill config is missing entirely (fresh checkout,
# broken vault). Engine bounds, not strategy — the YAML wins when present.
_DEFAULT_TTL_MINUTES = 15.0  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_MAX_PENDING = 5  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_MAX_REPLY_CHARS = 60  # arch:deterministic — fallback bound when skill YAML absent

# Punctuation stripped from the edges of a reply before matching.
_EDGE_PUNCT = ".,!?;:…—–-\"'()[]{}«»„“”‘’ \t\r\n"


@dataclass
class PendingAction:
    """One action awaiting user confirmation in one conversation."""

    conversation_id: str
    contract_action: str
    tool_name: str
    summary: str
    reason: str  # "contract_confirm" | "untrusted_content_escalation"
    reason_text: str
    created_mono: float
    created_iso: str
    agent_key: str = ""  # B5: the agent whose call asked — for the card and trust attribution
    armed: bool = False
    consumed_turn: str = ""  # correlation id of the turn that consumed it
    always_allowed: bool = False  # A2: may the card offer "Always allow"?
    payload_digest: str = ""  # Internal only. Never copy raw arguments into activity or notifications.

    def as_dict(self) -> dict:
        return {
            "conversation_id": self.conversation_id,
            "contract_action": self.contract_action,
            "tool_name": self.tool_name,
            "agent_key": self.agent_key,
            "summary": self.summary,
            "reason": self.reason,
            "reason_text": self.reason_text,
            "created_at": self.created_iso,
            "armed": self.armed,
            "always_allowed": self.always_allowed,
        }


def _asking_agent() -> str:
    """The acting agent at request time (B5) — a specialist inside a group
    thread or a bound thread, else main. Lazy import: security must not
    import the agent package at module load."""
    try:
        from agntspace.agent.current_agent import MAIN_AGENT_KEY, current_agent_key

        return current_agent_key() or MAIN_AGENT_KEY
    except Exception:  # noqa: BLE001
        return ""


@dataclass
class _ConfigCache:
    mtime: float = -1.0
    path: Path | None = None
    values: dict = field(default_factory=dict)


class ConfirmationGate:
    """Per-conversation pending-confirmation store + principal reply classifier.

    The working set is process-local; ``store`` (A2) is the durable twin in
    agntspace.db — written through on every change and hydrated at every
    turn start (see the module docstring for the restart semantics). With
    no store (tests, embedded use) the gate is exactly the pre-A2
    process-local gate: a restart voids everything and fails CLOSED.
    """

    def __init__(
        self, vault_dir: Path | None = None, activity: Any = None, *, store: Any = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._activity = activity
        self._store = store  # ConfirmationStore | None
        # conversation_id -> {contract_action: PendingAction}
        self._pending: dict[str, dict[str, PendingAction]] = {}
        self._config_cache = _ConfigCache()
        # conversation_id -> recent declines (hydrated from the store)
        self._recent_declines: dict[str, list[dict]] = {}
        # Hooks injected by the Agent: notifier on a new ask, trust signal
        # on a decline. Fail-soft; never awaited inside the gate.
        self._on_request: Callable[[PendingAction], Any] | None = None
        self._on_decline: Callable[[list[PendingAction], str], Any] | None = None
        # Wall clock, overridable in tests.
        self._now: Callable[[], datetime] = lambda: datetime.now(UTC)

    # ── configuration (skill YAML, mtime-cached) ─────────────────────

    def _config(self) -> dict:
        from agntspace.infra.language_patterns import resolve_pattern_path

        path = resolve_pattern_path(_CONFIG_RELATIVE, self._vault_dir)
        cache = self._config_cache
        if path is None:
            return cache.values or {}
        try:
            mtime = path.stat().st_mtime
        except OSError:
            return cache.values or {}
        if cache.path == path and cache.mtime == mtime:
            return cache.values
        values: dict = {}
        try:
            import yaml

            with open(path, encoding="utf-8") as f:
                loaded = yaml.safe_load(f)
            if isinstance(loaded, dict):
                values = loaded
        except Exception:
            log.warning("action-confirmation config unreadable: %s", path, exc_info=True)
        self._config_cache = _ConfigCache(mtime=mtime, path=path, values=values)
        return values

    def _ttl_seconds(self) -> float:
        try:
            return max(60.0, float(self._config().get("pending_ttl_minutes", _DEFAULT_TTL_MINUTES)) * 60.0)
        except (TypeError, ValueError):
            return _DEFAULT_TTL_MINUTES * 60.0

    def _max_pending(self) -> int:
        try:
            return max(1, int(self._config().get("max_pending_per_conversation", _DEFAULT_MAX_PENDING)))
        except (TypeError, ValueError):
            return _DEFAULT_MAX_PENDING

    def _max_reply_chars(self) -> int:
        try:
            return max(10, int(self._config().get("max_reply_chars", _DEFAULT_MAX_REPLY_CHARS)))
        except (TypeError, ValueError):
            return _DEFAULT_MAX_REPLY_CHARS

    def _always_allow_reasons(self) -> set[str]:
        raw = self._config().get("always_allow_reasons")
        if isinstance(raw, list) and raw:
            return {str(r).strip() for r in raw if str(r).strip()}
        return {"contract_confirm"}  # arch:deterministic — fallback bound when skill YAML absent

    def _never_always_allow(self) -> set[str]:
        raw = self._config().get("never_always_allow")
        if isinstance(raw, list):
            return {str(r).strip() for r in raw if str(r).strip()}
        return set()

    def _recent_declines_cfg(self) -> tuple[int, int]:
        raw = self._config().get("recent_declines")
        raw = raw if isinstance(raw, dict) else {}
        try:
            return max(0, int(raw.get("max_examples", 3))), max(0, int(raw.get("max_age_days", 14)))
        except (TypeError, ValueError):
            return 3, 14

    def can_always_allow(self, pending: PendingAction) -> bool:
        """May the card offer "Always allow" for this ask? Only a contract
        confirm-tier ask is a tier question (an untrusted-content or trust
        escalation would re-fire whatever the tier says), and the YAML's
        ``never_always_allow`` keeps the high-blast-radius actions per-use."""
        if pending.contract_action == "delete_transaction" or pending.reason not in self._always_allow_reasons():
            return False
        return pending.contract_action not in self._never_always_allow()

    def _phrases(self, relative: str) -> tuple[str, ...]:
        from agntspace.infra.language_patterns import load_keywords

        return load_keywords(relative, self._vault_dir)

    # ── reply classification (deterministic, principal-only input) ───

    @staticmethod
    def _strip_channel_prefix(text: str) -> str:
        """Drop a leading ``[Channel: … | Sender: …]`` head if present."""
        if not text.startswith("[Channel:"):
            return text
        end = text.find("]")
        if end == -1:
            return text
        return text[end + 1:].lstrip()

    @staticmethod
    def _normalize(text: str) -> str:
        collapsed = re.sub(r"\s+", " ", text).strip()
        return collapsed.strip(_EDGE_PUNCT).lower()

    @staticmethod
    def _starts_with_phrase(normalized: str, phrase: str) -> bool:
        """True when ``normalized`` begins with ``phrase`` at a word boundary."""
        if not normalized.startswith(phrase):
            return False
        if len(normalized) == len(phrase):
            return True
        return not normalized[len(phrase)].isalnum()

    def classify_reply(self, text: str) -> str | None:
        """Classify a principal-authored reply: "affirm" | "reject" | None.

        Deterministic and conservative by design — this is a security gate,
        so a miss (user must repeat 'confirm') is always preferable to a
        false arm. Text carrying a prompt-guard envelope is NEVER classified:
        external content cannot confirm anything.
        """
        if not text:
            return None
        from agntspace.security.prompt_guard import has_envelope

        if has_envelope(text):
            return None
        body = self._strip_channel_prefix(text)
        normalized = self._normalize(body)
        if not normalized:
            return None
        max_chars = self._max_reply_chars()
        affirms = self._phrases(_AFFIRM_RELATIVE)
        rejects = self._phrases(_REJECT_RELATIVE)

        # Rejection wins: an ambiguous "yes but no" must never arm.
        for phrase in rejects:
            if normalized == phrase or (
                len(normalized) <= max_chars and self._starts_with_phrase(normalized, phrase)
            ):
                return "reject"
        for phrase in affirms:
            if normalized == phrase:
                return "affirm"
            if len(normalized) <= max_chars and self._starts_with_phrase(normalized, phrase):
                # A short affirm-led reply that also names a rejection word
                # ("yes but don't send it") stays unclassified.
                if any(re.search(rf"\b{re.escape(r)}\b", normalized) for r in rejects):
                    return None
                return "affirm"
        return None

    # ── store lifecycle ──────────────────────────────────────────────

    # ── persistence plumbing (A2) ─────────────────────────────────────

    def _age_seconds(self, pending: PendingAction) -> float:
        try:
            created = datetime.fromisoformat(pending.created_iso)
            if created.tzinfo is None:
                created = created.replace(tzinfo=UTC)
            return (self._now() - created).total_seconds()
        except Exception:
            return 0.0

    def _row(self, pending: PendingAction) -> dict:
        from datetime import timedelta
        try:
            created = datetime.fromisoformat(pending.created_iso)
        except Exception:
            created = self._now()
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        return {
            "conversation_id": pending.conversation_id,
            "contract_action": pending.contract_action,
            "tool_name": pending.tool_name,
            "agent_key": pending.agent_key,
            "summary": pending.summary,
            "reason": pending.reason,
            "reason_text": pending.reason_text,
            "created_at": created.isoformat(),
            "expires_at": (created + timedelta(seconds=self._ttl_seconds())).isoformat(),
            "armed": pending.armed,
            "payload_digest": pending.payload_digest,
            "consumed_turn": pending.consumed_turn,
        }

    def _schedule(self, coro: Any) -> None:
        """Run a store coroutine on the running loop, fire-and-forget. With
        no loop (sync unit tests) the coroutine is closed unawaited."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            coro.close()
            return
        task = loop.create_task(coro)
        task.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)

    def _persist(self, pending: PendingAction) -> None:
        if self._store is not None:
            self._schedule(self._store.upsert(self._row(pending)))

    def _unpersist(self, conversation_id: str, contract_action: str) -> None:
        if self._store is not None:
            self._schedule(self._store.delete(conversation_id, contract_action))

    async def hydrate(self, conversation_id: str) -> None:
        """Pull this conversation's durable rows into the working set.

        Called at every turn start and before every read surface. A row the
        store reports expired is logged once; an armed row (a phone approval
        from another process) arms the in-memory record; recent declines
        are loaded for the turn note. Never raises."""
        if self._store is None or not conversation_id:
            return
        try:
            rows = await self._store.load(conversation_id)
        except Exception:
            log.debug("confirmation hydrate failed", exc_info=True)
            rows = []
        bucket = self._pending.setdefault(conversation_id, {})
        for r in rows:
            if r.get("expired"):
                existing = bucket.pop(r["contract_action"], None)
                if existing is not None:
                    self._log(
                        "confirmation_expired",
                        f"Pending confirmation expired unanswered: {existing.tool_name} ({existing.contract_action})",
                        existing.as_dict(), importance="medium",
                    )
                continue
            existing = bucket.get(r["contract_action"])
            if existing is None:
                pending = PendingAction(
                    conversation_id=conversation_id,
                    contract_action=r["contract_action"],
                    tool_name=r.get("tool_name", ""),
                    agent_key=r.get("agent_key", "") or "",
                    summary=r.get("summary", ""),
                    reason=r.get("reason", "") or "contract_confirm",
                    reason_text=r.get("reason_text", ""),
                    created_mono=time.monotonic(),
                    created_iso=r.get("created_at", "") or self._now().isoformat(),
                    armed=bool(r.get("armed")),
                    payload_digest=r.get("payload_digest") or "",
                    consumed_turn=r.get("consumed_turn", ""),
                )
                pending.always_allowed = self.can_always_allow(pending)
                bucket[r["contract_action"]] = pending
            elif (
                r.get("armed") and not existing.armed
                and existing.payload_digest == (r.get("payload_digest") or "")
                and existing.created_iso == r.get("created_at")
            ):
                existing.armed = True
        if not bucket:
            self._pending.pop(conversation_id, None)
        try:
            limit, days = self._recent_declines_cfg()
            self._recent_declines[conversation_id] = await self._store.recent_declines(
                conversation_id, limit=limit, max_age_days=days,
            )
        except Exception:
            log.debug("recent declines hydrate failed", exc_info=True)

    def _purge_expired(self, conversation_id: str) -> list[PendingAction]:
        ttl = self._ttl_seconds()
        bucket = self._pending.get(conversation_id)
        if not bucket:
            return []
        expired = [p for p in bucket.values() if self._age_seconds(p) > ttl]
        for p in expired:
            bucket.pop(p.contract_action, None)
            self._unpersist(conversation_id, p.contract_action)
            self._log(
                "confirmation_expired",
                f"Pending confirmation expired unanswered: {p.tool_name} ({p.contract_action})",
                p.as_dict(), importance="medium",
            )
        if not bucket:
            self._pending.pop(conversation_id, None)
        return expired

    def request(
        self,
        conversation_id: str,
        contract_action: str,
        tool_name: str,
        summary: str,
        reason: str,
        reason_text: str = "",
        *,
        payload_digest: str = "",
    ) -> PendingAction | None:
        """Record an action as awaiting confirmation. Returns None when there
        is no conversation to ask in (autonomous scope — caller must refuse)."""
        if not conversation_id:
            return None
        self._purge_expired(conversation_id)
        bucket = self._pending.setdefault(conversation_id, {})
        existing = bucket.get(contract_action)
        if existing is not None and not existing.consumed_turn:
            if contract_action in TARGET_BOUND_ACTIONS and existing.summary != summary:
                # Do not silently retarget an outstanding card, armed or otherwise.
                return existing
            if existing.payload_digest != payload_digest:
                # The new request must have its own unarmed decision.
                bucket.pop(contract_action)
                existing = None
        if existing is not None and not existing.consumed_turn:
            # Re-request refreshes the ask (new TTL window, latest summary)
            # but never re-arms a not-yet-armed record.
            existing.created_mono = time.monotonic()
            existing.created_iso = self._now().isoformat()
            existing.summary = summary or existing.summary
            existing.tool_name = tool_name or existing.tool_name
            self._persist(existing)
            return existing
        if len(bucket) >= self._max_pending():
            oldest = min(bucket.values(), key=lambda p: p.created_mono)
            bucket.pop(oldest.contract_action, None)
            self._unpersist(conversation_id, oldest.contract_action)

        pending = PendingAction(
            conversation_id=conversation_id,
            contract_action=contract_action,
            tool_name=tool_name,
            summary=summary,
            reason=reason,
            reason_text=reason_text,
            created_mono=time.monotonic(),
            created_iso=self._now().isoformat(),
            agent_key=_asking_agent(),
            payload_digest=payload_digest,
        )
        pending.always_allowed = self.can_always_allow(pending)
        bucket[contract_action] = pending
        self._persist(pending)
        self._log(
            "confirmation_requested",
            f"Awaiting user confirmation: {tool_name} ({contract_action}) — {reason}",
            pending.as_dict(), importance="high",
        )
        if self._on_request is not None:
            try:
                self._on_request(pending)
            except Exception:
                log.debug("confirmation request hook failed", exc_info=True)
        return pending

    def _awaiting(self, conversation_id: str) -> list[PendingAction]:
        """Not-yet-armed, not-yet-consumed pending actions (post-purge)."""
        if not conversation_id:
            return []
        self._purge_expired(conversation_id)
        bucket = self._pending.get(conversation_id)
        if not bucket:
            return []
        return [p for p in bucket.values() if not p.armed and not p.consumed_turn]

    def awaiting(self, conversation_id: str) -> list[PendingAction]:
        """Public read of the not-yet-answered asks (post-purge)."""
        return self._awaiting(conversation_id)

    def arm_pending(
        self, conversation_id: str, *, via: str = "chat", actions: list[str] | None = None,
    ) -> list[PendingAction]:
        """Approve every awaiting confirmation in the conversation (or only
        ``actions`` when given — the per-action variant Always-allow uses).

        ONE arming path for both surfaces: the typed principal reply
        (``classify_and_update``) and the UI inline bar / API
        (``POST /api/confirmations/{id}/respond``) — so the activity trail
        cannot differ by surface. Returns the actions armed ([] = nothing
        was awaiting)."""
        awaiting = self._awaiting(conversation_id)
        if actions is not None:
            wanted = set(actions)
            awaiting = [p for p in awaiting if p.contract_action in wanted]
        if not awaiting:
            return []
        for p in awaiting:
            p.armed = True
            self._persist(p)
        self._log(
            "confirmation_granted",
            "User confirmed pending action(s): "
            + ", ".join(f"{p.tool_name} ({p.contract_action})" for p in awaiting)
            + f" (via {via})",
            {"conversation_id": conversation_id, "via": via,
             "actions": [p.as_dict() for p in awaiting]},
            importance="high",
        )
        return awaiting

    def void_pending(
        self, conversation_id: str, *, via: str = "chat", reason: str = "",
    ) -> list[PendingAction]:
        """Decline every awaiting confirmation in the conversation.

        Same single-path contract as ``arm_pending``. Returns the actions
        voided ([] = nothing was awaiting). ``reason`` is the user's own
        words (optional) — stored as a Rule-27 correction, shown to the model
        on the next turn, and fed to trust through the ``_on_decline`` hook."""
        awaiting = self._awaiting(conversation_id)
        if not awaiting:
            return []
        bucket = self._pending.get(conversation_id, {})
        reason = (reason or "").strip()
        for p in awaiting:
            bucket.pop(p.contract_action, None)
            self._unpersist(conversation_id, p.contract_action)
            decline = {
                "conversation_id": conversation_id, "contract_action": p.contract_action,
                "tool_name": p.tool_name, "summary": p.summary, "reason_text": reason,
                "via": via, "created_at": self._now().isoformat(),
            }
            self._recent_declines.setdefault(conversation_id, []).insert(0, decline)
            if self._store is not None:
                self._schedule(self._store.record_decline(decline))
        if not bucket:
            self._pending.pop(conversation_id, None)
        self._log(
            "confirmation_declined",
            "User declined pending action(s): "
            + ", ".join(f"{p.tool_name} ({p.contract_action})" for p in awaiting)
            + f" (via {via})" + (f" — reason: {reason}" if reason else ""),
            {"conversation_id": conversation_id, "via": via, "reason": reason,
             "actions": [p.as_dict() for p in awaiting]},
            importance="high",
        )
        if self._on_decline is not None:
            try:
                self._on_decline(awaiting, reason)
            except Exception:
                log.debug("confirmation decline hook failed", exc_info=True)
        return awaiting

    def classify_and_update(self, conversation_id: str, text: str) -> tuple[str | None, list[PendingAction]]:
        """Turn-start hook: classify the principal's message against pending
        confirmations. Returns ``(verdict, affected)`` where verdict is
        "armed" | "voided" | None. No-op when nothing is pending."""
        if not self._awaiting(conversation_id):
            return None, []
        verdict = self.classify_reply(text)
        if verdict == "affirm":
            return "armed", self.arm_pending(conversation_id, via="chat")
        if verdict == "reject":
            return "voided", self.void_pending(conversation_id, via="chat")
        return None, []

    def consume(
        self, conversation_id: str, contract_action: str, *,
        archive_summary: str = "", payload_digest: str = "",
    ) -> bool:
        """One-shot approval check at tool-execution time.

        Exact tool approvals cover a single execution of the bound call.
        Legacy unbound direct callers retain their same-turn semantics.
        A new bound call can never use a legacy unbound approval.
        For a ``TARGET_BOUND_ACTIONS`` action the caller passes the card it
        would show now (``archive_summary``), and only an identical card
        consumes the approval.
        """
        if not conversation_id:
            return False
        self._purge_expired(conversation_id)
        bucket = self._pending.get(conversation_id)
        if not bucket:
            return False
        pending = bucket.get(contract_action)
        if pending is None or not pending.armed:
            return False
        if pending.payload_digest != payload_digest or (payload_digest and pending.consumed_turn):
            return False
        if contract_action in TARGET_BOUND_ACTIONS and (
            not archive_summary or pending.summary != archive_summary
        ):
            return False
        try:
            from agntspace.activity.decisions import current_correlation_id

            turn = current_correlation_id() or ""
        except Exception:
            turn = ""
        if pending.consumed_turn and pending.consumed_turn != turn:
            # Armed approval already spent in an earlier turn — drop it.
            bucket.pop(contract_action, None)
            self._unpersist(conversation_id, contract_action)
            return False
        if not pending.consumed_turn:
            pending.consumed_turn = turn or "consumed"
            self._persist(pending)
            self._log(
                "confirmation_consumed",
                f"Confirmed action executed: {pending.tool_name} ({contract_action})",
                pending.as_dict(), importance="medium",
            )
        return True

    def pending_for(self, conversation_id: str) -> list[PendingAction]:
        self._purge_expired(conversation_id)
        return list(self._pending.get(conversation_id, {}).values())

    def list_pending(self) -> dict:
        """Rule-20 shape over THIS process's working set (expired purged)."""
        for conv in list(self._pending):
            self._purge_expired(conv)
        items = [p.as_dict() for bucket in self._pending.values() for p in bucket.values()]
        return {"items": items, "total": len(items), "has_more": False}

    async def list_pending_async(self) -> dict:
        """Rule-20 shape whose ``total`` is the durable store's true count —
        rows another process holds are counted even when they are not in
        this working set (``has_more`` then says so)."""
        data = self.list_pending()
        if self._store is None:
            return data
        try:
            total = await self._store.count_all()
        except Exception:
            return data
        total = max(total, len(data["items"]))
        return {"items": data["items"], "total": total, "has_more": total > len(data["items"])}

    # ── LLM-facing result + system-note builders ─────────────────────

    @staticmethod
    def needs_confirmation_result(pending: PendingAction, *, always_allowed: bool | None = None) -> dict:
        """The structured tool result for a gated call. English on purpose —
        it instructs the LLM, which relays in the user's language."""
        causes = {
            "contract_confirm": "your contract lists this action under 'confirm'",
            "untrusted_content_escalation": (
                "this conversation contains untrusted external content "
                "(web scraping, channel message, or MCP result) — this is a "
                "prompt-injection defense"
            ),
            "trust_escalation": (
                "the agent's earned trust level for this domain requires "
                "user approval before autonomous actions"
            ),
            "site_policy_confirm": (
                "this site's browser policy is 'confirm' (Settings → Computer): "
                "every act on it asks, whatever trust has earned"
            ),
        }
        cause = causes.get(pending.reason, causes["contract_confirm"])
        return {
            "error": (
                f"Action '{pending.contract_action}' requires the user's confirmation "
                f"because {cause}. The action was NOT performed. "
                f"Tell the user, in their language, exactly what you are about to do "
                f"({pending.tool_name}: {pending.summary or 'no details'}) and that "
                f"replying 'confirm' approves it and 'cancel' declines it. "
                f"Do NOT call this tool again until the user has confirmed."
            ),
            "needs_confirmation": True,
            "requires_confirmation": True,
            "reason": pending.reason,
            "contract_action": pending.contract_action,
            # Display fields for the chat UI's inline Approve/Decline bar
            # (the confirmation_request stream chunk is built from this
            # dict — one shape, no drift). Harmless extras to the LLM.
            "tool_name": pending.tool_name,
            "agent_key": pending.agent_key,
            "summary": pending.summary,
            "always_allowed": bool(pending.always_allowed if always_allowed is None else always_allowed),
        }

    def turn_note(self, conversation_id: str, verdict: str | None, affected: list[PendingAction]) -> str:
        """The per-turn system note: the arm/void verdict (when one fired) plus
        the conversation's recent declines (Rule 27 — the model must not ask
        the same thing again). "" when there is nothing to say."""
        parts: list[str] = []
        if verdict:
            parts.append(self.system_note(verdict, affected))
        else:
            # An approval armed OUTSIDE this turn's text — the chat bar's route,
            # a phone button (another process), a hydrated row — must still tell
            # the model to re-issue the call, or the arm is never consumed.
            armed = [p for p in self._pending.get(conversation_id, {}).values()
                     if p.armed and not p.consumed_turn]
            if armed:
                parts.append(self.system_note("armed", armed))
        declines = self._recent_declines.get(conversation_id) or []
        limit, _days = self._recent_declines_cfg()
        if declines and limit > 0:
            lines = []
            for d in declines[:limit]:
                why = f' — their reason: "{d["reason_text"]}"' if d.get("reason_text") else ""
                lines.append(f"- {d.get('tool_name') or d.get('contract_action')} ({d.get('contract_action')}): {d.get('summary') or 'no details'}{why}")
            parts.append(
                "[RECENT DECLINES] The user recently declined these actions in this "
                "conversation. Do NOT propose the same action the same way again; "
                "offer an alternative or ask what they want changed:\n" + "\n".join(lines)
            )
        return "\n\n".join(parts)

    @staticmethod
    def system_note(verdict: str, affected: list[PendingAction]) -> str:
        """Per-turn system-prompt note after an arm/void, so the LLM knows to
        re-issue (or drop) the gated tool call. Never persisted."""
        names = ", ".join(f"{p.tool_name} ({p.contract_action})" for p in affected)
        if verdict == "armed":
            return (
                "[CONFIRMATION GRANTED] The user just confirmed the pending "
                f"action(s): {names}. Re-issue the corresponding tool call(s) now "
                "to complete the request — the approval is one-shot and expires "
                "if unused."
            )
        return (
            "[CONFIRMATION DECLINED] The user declined the pending "
            f"action(s): {names}. Do not retry them. Briefly acknowledge the "
            "cancellation and ask what they would like instead."
        )

    # ── internals ────────────────────────────────────────────────────

    def _log(self, action: str, summary: str, details: dict, *, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log("contract", action, summary, details, importance=importance)
        except Exception:
            log.debug("confirmation activity log failed", exc_info=True)
