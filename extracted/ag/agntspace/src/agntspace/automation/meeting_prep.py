"""Proactive meeting-prep briefs (Calendar v2 **P5**).

Shortly before a meeting, deliver a short brief: who is coming, what the vault
already knows about them, and when the user last spoke to them.

**The gap this closes was never retrieval.** The facts sat in the knowledge
graph, the past meetings sat in the calendar, and the user walked into the call
with neither, because nothing was watching the clock and deciding *now is when
this matters*. Everything here is assembly and timing over substrates that
already existed.

**Scheduler-process-only**, for the same reason the reminder dispatcher is: a
multiplexed install runs web + worker + scheduler, and three loops would each
deliver the same brief. The `calendar_prep_log` row is bookkeeping against
restarts, not a defence against that race — three processes can all read
"not yet sent" before any of them writes.

**Rule 16 is the whole design.** The engine retrieves facts and labels how it
knows each one; the prompt (in the skill YAML, never here) forbids the model
from adding to them. If the LLM is unavailable the brief degrades to the plain
fact list and says so in the log — Rule 12's "surface to the user" branch, not
a silent fallback. What it must never do is skip a meeting quietly.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agntspace.automation.supplier_follow_up import SupplierCorrespondence
    from agntspace.security.contract import ContractEnforcer

log = logging.getLogger(__name__)

# Structural work bounds, not strategy. The tunable horizons live in
# defaults/skills/core/meeting-prep/config/prep.yaml.
# arch:deterministic — query/loop work bounds
_MAX_OCCURRENCES_SCANNED = 200
_LLM_TIMEOUT_SECONDS = 45.0


class MeetingPrepBriefer:
    """Watches for meetings starting soon and briefs the user before them."""

    def __init__(
        self,
        store: Any,
        *,
        service: Any = None,
        graph: Any = None,
        llm: Any = None,
        channels: Any = None,
        activity: Any = None,
        skill_loader: Any = None,
        now_fn: Any = None,
    ) -> None:
        self._store = store
        self._service = service
        self._graph = graph
        self._llm = llm
        self._channels = channels
        self._activity = activity
        self._skills = skill_loader
        self._now = now_fn or (lambda: datetime.now(UTC))
        self._task: asyncio.Task | None = None
        self._stopping = False

    # ── config (Rule 12: policy lives in YAML) ──

    def _policy(self) -> dict:
        if self._skills is None:
            return {}
        try:
            cfg = self._skills.load_skill_config_file("meeting-prep", "prep.yaml")
            return cfg if isinstance(cfg, dict) else {}
        except Exception:  # noqa: BLE001 — config read must never stop the loop
            log.debug("meeting-prep prep.yaml unreadable", exc_info=True)
            return {}

    def _int(self, key: str, default: int) -> int:
        try:
            return int(self._policy().get(key, default))
        except (TypeError, ValueError):
            return default

    @property
    def enabled(self) -> bool:
        value = self._policy().get("enabled", True)
        return bool(value) if isinstance(value, bool) else str(value).lower() not in ("false", "0", "no")

    @property
    def poll_interval_seconds(self) -> float:
        return float(max(15, self._int("poll_interval_seconds", 120)))

    # ── lifecycle (mirrors ReminderDispatcher) ──

    def start(self) -> None:
        """Arm the loop. Idempotent; safe to call when already running."""
        if self._task is not None and not self._task.done():
            return
        self._stopping = False
        try:
            self._task = asyncio.create_task(self._loop(), name="calendar-meeting-prep")
            log.info(
                "Meeting-prep briefer armed (poll %.0fs, lead %dm, enabled=%s)",
                self.poll_interval_seconds, self._int("lead_minutes", 30), self.enabled,
            )
        except RuntimeError:
            log.debug("meeting-prep: no running loop; not armed")

    async def stop(self) -> None:
        self._stopping = True
        task = self._task
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        self._task = None

    async def _loop(self) -> None:
        while not self._stopping:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 — a bad pass must not kill the loop
                log.exception("meeting-prep pass failed")
            try:
                await asyncio.sleep(self.poll_interval_seconds)
            except asyncio.CancelledError:
                raise

    # ── the pass ──

    async def run_once(self) -> dict:
        """One pass. Never raises; returns a report dict."""
        report: dict[str, Any] = {
            "considered": 0, "sent": 0, "deferred": 0, "queued": 0,
            "skipped_no_context": 0, "expired": 0, "already_sent": 0,
        }
        if self._store is None:
            return report
        if not self.enabled:
            report["disabled"] = True
            return report

        due = await self._due_meetings(report)
        if not due:
            return report

        quiet_cfg = self._load_quiet_hours()
        for occurrence in due[: self._int("max_briefs_per_pass", 3)]:
            outcome = await self._brief(occurrence, quiet_cfg)
            report[outcome] = report.get(outcome, 0) + 1
        # A pass that ACTED is worth a line. Passes that find nothing stay
        # silent (this polls every 2 minutes); without this the loop was
        # entirely unobservable — it ran for hours today with no way to tell
        # whether it had ever considered anything.
        if report["considered"]:
            log.info(
                "Meeting-prep pass: %d considered, %d sent, %d queued, "
                "%d deferred, %d no-context, %d already-sent",
                report["considered"], report["sent"], report["queued"],
                report["deferred"], report["skipped_no_context"], report["already_sent"],
            )
        return report

    async def _due_meetings(self, report: dict) -> list[dict]:
        """Occurrences starting inside the lead window that still need a brief."""
        now = self._now()
        lead = timedelta(minutes=self._int("lead_minutes", 30))
        window = timedelta(minutes=self._int("window_minutes", 10))
        expiry = timedelta(minutes=self._int("expiry_minutes", 5))

        try:
            local_today = now.astimezone(self._tz()).date()
            found = await self._store.list_occurrences(
                start=local_today.isoformat(),
                end=(local_today + timedelta(days=2)).isoformat(),
                limit=_MAX_OCCURRENCES_SCANNED,
            )
        except Exception:  # noqa: BLE001
            log.debug("meeting-prep: could not list occurrences", exc_info=True)
            return []

        eligible_raw = self._policy().get("eligible_categories")
        eligible = (
            {str(c).strip().lower() for c in eligible_raw}
            if isinstance(eligible_raw, list)
            else {"meeting", ""}
        )
        require_people = bool(self._policy().get("require_people", True))

        due: list[dict] = []
        for occurrence in found.get("events") or []:
            if (occurrence.get("status") or "") == "cancelled" or occurrence.get("all_day"):
                continue
            if (occurrence.get("category") or "").strip().lower() not in eligible:
                continue
            starts = _parse_instant(str(occurrence.get("sort_start") or ""))
            if starts is None:
                continue
            until = starts - now
            # Already started (beyond the grace): a prep note arriving after the
            # meeting is noise that looks like the system working. Marked so it
            # cannot be re-picked on the next pass.
            if until < -expiry:
                continue
            if not (lead - window <= until <= lead + window):
                continue

            report["considered"] += 1
            event_id = str(occurrence.get("master_event_id") or occurrence.get("event_id") or "")
            key = str(occurrence.get("occurrence_key") or occurrence.get("start") or "")
            try:
                if await self._store.prep_already_sent(event_id, key):
                    report["already_sent"] += 1
                    continue
            except Exception:  # noqa: BLE001 — a bookkeeping read must not block a brief
                log.debug("meeting-prep: prep-log read failed", exc_info=True)
            if require_people and not _people_of(occurrence):
                continue
            due.append(occurrence)
        return due

    async def _brief(self, occurrence: dict, quiet_cfg: dict) -> str:
        """Gather, render and deliver one brief. Returns the report key."""
        from agntspace.activity.delivery import deliver_to_user

        event_id = str(occurrence.get("master_event_id") or occurrence.get("event_id") or "")
        key = str(occurrence.get("occurrence_key") or occurrence.get("start") or "")

        people = await self.gather_context(occurrence)
        has_context = any(p.get("facts") or p.get("last_met") for p in people)
        if not has_context and bool(self._policy().get("skip_if_no_context", True)):
            # Deliberately NOT recorded as sent: if the user adds notes about
            # this person in the next ten minutes, the brief becomes worth
            # sending and the next pass should pick it up.
            return "skipped_no_context"

        message = await self.render_brief(occurrence, people)
        if not message:
            return "skipped_no_context"

        delivery = await deliver_to_user(
            self._channels, message,
            purpose="meeting-prep",
            activity=self._activity,
            quiet_hours=quiet_cfg,
        )
        status = delivery.get("status")
        if status == "queued":
            # NOBODY could receive it. Left unrecorded so it retries when a
            # channel connects — but announced, because a brief that is composed
            # (at real LLM cost) and then evaporates with no trace is exactly the
            # silent failure this module's docstring forbids. `deliver_to_user`
            # only logs when connected channels EXISTED and failed; the
            # no-channel-at-all case reaches it with an empty `attempted` and
            # returns silently, so the announcement has to happen here. Mirrors
            # `reminder_undelivered` in the P2 dispatcher.
            self._log_event(
                "meeting_prep_undelivered",
                f"Meeting brief for '{occurrence.get('summary') or 'meeting'}' "
                "could not be delivered (no channel connected)",
                {"event_id": event_id, "occurrence": key, "purpose": "meeting-prep"},
                "high",
            )
            return "queued"
        if status != "sent":
            # Quiet hours. Legitimately not an error: stays unrecorded so the
            # next pass retries, until the expiry check drops it.
            return "deferred"

        try:
            await self._store.record_prep_sent(event_id, key)
        except Exception:  # noqa: BLE001
            log.debug("meeting-prep: could not record prep-log row", exc_info=True)
        self._log_event(
            "meeting_prep_delivered",
            f"Meeting brief delivered via {delivery.get('channel')}: "
            f"{occurrence.get('summary') or 'meeting'}",
            {
                "event_id": event_id,
                "occurrence": key,
                "channel": delivery.get("channel"),
                "people": [p.get("name") for p in people],
                "facts_cited": sum(len(p.get("facts") or []) for p in people),
            },
            "medium",
        )
        return "sent"

    async def prepare_supplier_follow_up(
        self, *, contract: ContractEnforcer, mail: SupplierCorrespondence,
        event_id: str, max_age: timedelta, template: str,
    ) -> dict:
        """Explicit private preparation only. Never enters the briefing delivery loop."""
        from agntspace.automation.supplier_follow_up import prepare

        if not self.enabled or self._store is None or contract is None:
            return {"status": "held", "reason": "unavailable", "sent": False}
        result = await prepare(
            self._store, contract=contract, mail=mail, event_id=event_id, now=self._now(),
            max_age=max_age, template=template,
        )
        if result.get("changed"):
            # Keep correspondence and meeting details out of the activity stream.
            self._log_event(
                "supplier_preparation_changed",
                f"Private supplier preparation {result['status']}",
                {key: result[key] for key in ("id", "revision", "status", "reason", "sent")},
                importance="low",
            )
        return result

    # ── context gathering (deterministic; no LLM) ──

    async def gather_context(self, occurrence: dict) -> list[dict]:
        """What the vault knows about the people in this meeting.

        Each fact carries the provenance the retrieval layer gave it, so the
        brief can distinguish a linked event from a name matched in a title.
        Public because the on-demand path and the tests both use it.
        """
        names = _people_of(occurrence)[: self._int("max_people_per_meeting", 5)]
        max_facts = self._int("max_facts_per_person", 5)
        out: list[dict] = []
        for name in names:
            entry: dict[str, Any] = {"name": name, "facts": [], "last_met": None}
            entry["facts"] = self._facts_for(name, max_facts)
            if self._service is not None:
                try:
                    context = await self._service.last_met(name)
                    if context.get("last_met"):
                        entry["last_met"] = context["last_met"]
                        entry["days_since"] = context.get("days_since")
                except Exception:  # noqa: BLE001 — one person failing must not lose the rest
                    log.debug("meeting-prep: last_met failed for %s", name, exc_info=True)
            out.append(entry)
        return out

    def _facts_for(self, name: str, limit: int) -> list[str]:
        """Top graph facts about a person, highest effective weight first."""
        if self._graph is None:
            return []
        try:
            # The brief is a prompt: leave out facts read from a gated folder
            # when the model is a cloud model.
            _withhold = getattr(self._graph, "gated_facts_withheld", None)
            _kw = {"exclude_gated": True} if callable(_withhold) and _withhold() else {}
            result = self._graph.query_entity(name, depth=1, **_kw)
        except Exception:  # noqa: BLE001 — an unknown name is not an error
            log.debug("meeting-prep: graph query failed for %s", name, exc_info=True)
            return []
        if not isinstance(result, dict):
            return []
        facts: list[tuple[float, str]] = []
        for predicate, entries in (result.get("facts") or {}).items():
            for entry in entries if isinstance(entries, list) else []:
                if not isinstance(entry, dict):
                    continue
                value = str(entry.get("value") or "").strip()
                if not value:
                    continue
                weight = entry.get("effective_weight")
                facts.append((
                    float(weight) if isinstance(weight, int | float) else 0.0,
                    f"{predicate.replace('_', ' ')} {value}",
                ))
        facts.sort(key=lambda f: f[0], reverse=True)
        return [text for _w, text in facts[:limit]]

    # ── rendering ──

    async def render_brief(self, occurrence: dict, people: list[dict]) -> str:
        """Prose brief via the LLM, or the plain fact list when it can't run.

        The degraded path is DECLARED (logged + activity event), not silent:
        the facts are real either way, only the writing is missing.
        """
        policy = self._policy()
        raw_labels = policy.get("provenance_labels")
        block = _render_people_block(
            people, raw_labels if isinstance(raw_labels, dict) else None,
        )
        prompt_template = str(policy.get("brief_prompt") or "")
        when = _render_when(occurrence, self._tz())
        header = (
            f"{occurrence.get('summary') or 'Meeting'} - {when}"
            + (f" @ {occurrence.get('location')}" if occurrence.get("location") else "")
        )

        if self._llm is None or not prompt_template:
            return self._degraded(header, block, reason="no_llm" if self._llm is None else "no_prompt")

        prompt = prompt_template.format(
            summary=occurrence.get("summary") or "Meeting",
            when=when,
            location=occurrence.get("location") or "(none)",
            people_block=block,
        )
        # The real contract is complete(messages=[Message(...)]) -> LLMResponse.
        # Passing a bare prompt string raises AttributeError deep inside
        # _build_messages ('str' has no attribute 'role') — which the except
        # below would quietly turn into a permanently degraded brief. The
        # sibling calendar detector shipped exactly that bug.
        from agntspace.llm.base import Message

        try:
            response = await asyncio.wait_for(
                self._llm.complete(messages=[Message(role="user", content=prompt)]),
                timeout=_LLM_TIMEOUT_SECONDS,
            )
        except TimeoutError:
            return self._degraded(header, block, reason="llm_timeout")
        except Exception:  # noqa: BLE001 — any provider failure degrades, never crashes
            log.debug("meeting-prep: LLM call failed", exc_info=True)
            return self._degraded(header, block, reason="llm_error")

        text = str(getattr(response, "content", "") or "").strip()
        # Garbage-but-"successful" output counts as failure (the never-fail-
        # silently law): an empty or one-word brief is not a brief.
        if len(text) < 20:
            return self._degraded(header, block, reason="llm_junk")
        return f"{header}\n\n{text}"

    def _degraded(self, header: str, block: str, *, reason: str) -> str:
        """The fact list, unwritten. Announced so it is never mistaken for
        the normal path."""
        log.info("meeting-prep: delivering un-prosed brief (%s)", reason)
        self._log_event(
            "meeting_prep_degraded",
            f"Meeting brief sent without LLM prose ({reason})",
            {"reason": reason},
            "low",
        )
        return f"{header}\n\n{block}".strip()

    # ── plumbing ──

    def _tz(self):
        if self._service is not None:
            with_tz = getattr(self._service, "_tz", None)
            if callable(with_tz):
                return with_tz()
        from agntspace.infra.timezone import get_tz

        return get_tz()

    def _load_quiet_hours(self) -> dict:
        from agntspace.activity.delivery import load_quiet_hours

        return load_quiet_hours(self._skills)

    def _log_event(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent", action=action, summary=summary,
                details=details, importance=importance,
            )
        except Exception:  # noqa: BLE001 — activity logging is never load-bearing
            log.debug("meeting-prep: activity log failed", exc_info=True)


# ── module helpers ───────────────────────────────────────────────────


def _parse_instant(raw: str) -> datetime | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _people_of(occurrence: dict) -> list[str]:
    """Attendee names on the invitation, de-duplicated, order preserved.

    Falls back to the address' local part when an invitee has no display name —
    "anna.berg" is a worse handle than "Anna Berg" and a better one than
    nothing.
    """
    names: list[str] = []
    seen: set[str] = set()
    for attendee in occurrence.get("attendees") or []:
        if not isinstance(attendee, dict):
            continue
        name = str(attendee.get("name") or "").strip()
        if not name:
            name = str(attendee.get("email") or "").strip().split("@")[0].replace(".", " ").title()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


def _render_when(occurrence: dict, tz) -> str:
    instant = _parse_instant(str(occurrence.get("sort_start") or ""))
    if instant is None:
        return str(occurrence.get("start") or "")
    return instant.astimezone(tz).strftime("%a %d %b, %H:%M")


def _render_people_block(people: list[dict], labels: dict | None = None) -> str:
    """The retrieved facts, with provenance, for the prompt AND for the
    degraded delivery. One renderer so the two can never drift.

    ``labels`` comes from ``prep.yaml`` — the wording is user-visible in
    degraded mode, so it is phrasing rather than an internal enum. With no
    config the RAW match key is shown (``[summary]``) instead of an invented
    English word: an unlabelled truth beats a fabricated label.
    """
    if not people:
        return "No attendees recorded for this meeting."
    labels = labels or {}
    fact_label = str(labels.get("fact") or "fact")
    lines: list[str] = []
    for person in people:
        lines.append(f"{person.get('name', '')}:")
        last = person.get("last_met")
        if isinstance(last, dict):
            match = str(last.get("match") or "")
            label = str(labels.get(match) or match)
            days = person.get("days_since")
            ago = f", {days} days ago" if isinstance(days, int) else ""
            suffix = f" [{label}]" if label else ""
            lines.append(
                f"  - last met: {str(last.get('start') or '')[:16]}"
                f" \"{last.get('summary') or ''}\"{ago}{suffix}"
            )
        for fact in person.get("facts") or []:
            lines.append(f"  - {fact} [{fact_label}]")
        if not last and not (person.get("facts") or []):
            lines.append("  - nothing known about this person in the vault")
    return "\n".join(lines)
