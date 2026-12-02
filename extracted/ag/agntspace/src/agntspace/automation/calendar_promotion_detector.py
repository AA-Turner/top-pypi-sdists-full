"""Calendar-promotion detector — the Rule 21 EYES for date-bound open loops.

The motivating incident (2026-07-18): the user said *"remind me that today and
going forward is the birthday of my friend Aurelijus Slezas"*. The agent called
``capture_open_loop`` and answered honestly that it had no recurring-reminder
tool. The request became one row in ``memory/captured-open-loops.json`` with no
date parsed, no recurrence, and no reminder — and ``filter_by_age`` will
eventually drop it silently.

Calendar v2 gave that request a home (``create_event`` with an ``rrule``,
``record_person_date`` for a person's date) and fixed the tool descriptions so
new requests route correctly. This module is the half that heals what is
ALREADY stranded: it re-reads the open-loop store, asks the model which entries
are genuinely date-bound or recurring, and files each as a user-reviewable
``calendar-promotion`` proposal. Approving it creates the real event.

Rule 21 shape, same as its siblings:

- **Eyes**: this detector, heartbeat-driven on a YAML cadence.
- **Mouth**: a ``calendar-promotion`` capability proposal.
- **Inbox**: the unified ``/proposals`` feed.
- **Action**: approve → ``CalendarService.record_person_date`` (person dates)
  or ``CalendarStore.create_agent_event`` (everything else), then the open
  loop is resolved so it cannot be proposed twice.

**Why the LLM is here and not a regex.** Deciding "is *this sentence* about a
date?" is a language judgment in whatever language the user writes (Rule 11) —
a date regex would be an English-only heuristic and exactly the hardcoded
strategy Rule 12 forbids. The engine is deterministic around it: which loops to
consider, how many to propose, what shape the answer must take, and the refusal
to invent a date the user never gave (Rule 16). Everything tunable lives in
``defaults/skills/_meta/calendar-promotion-detect/config/detect.yaml``.

**Nothing is auto-created.** The detector only proposes; the user approves. At
higher trust that could change, but a wrong auto-created recurring event is a
notification the user gets every year forever.
"""

from __future__ import annotations

import json
import logging
from datetime import date
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "calendar-promotion"

# The classifier's answer shape. Structural, not strategy — the engine has to
# know which keys to read, and a model returning something else is an error.
_REQUIRED_KEYS = ("text", "is_date_bound")  # arch:deterministic — response schema


class CalendarPromotionDetector:
    """Heartbeat-driven scan: date-bound open loops → calendar proposals.

    Exposes ``enabled`` / ``cadence_hours`` for the heartbeat's shared cadence
    gate, mirroring the sibling detectors (the heartbeat owns the throttle).
    """

    def __init__(
        self,
        vault_dir,
        *,
        llm: Any = None,
        vault_reader: Any = None,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._llm = llm
        self._vault = vault_reader
        self._config = config or {}
        self._activity = None  # set by main.py wiring
        self._contract = None  # set by main.py wiring

    # ── Config properties (heartbeat reads these; YAML is the strategy) ──

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 3))

    @property
    def max_loops_examined(self) -> int:
        """Upper bound on loops sent to the classifier in one cycle."""
        return int(self._config.get("max_loops_examined", 40))

    @property
    def classifier_prompt(self) -> str:
        return str(self._config.get("classifier_prompt") or "").strip()

    def _load_open_loops(self) -> list[dict]:
        """The loops that are open RIGHT NOW — the list the store shows.

        Reads through ``current_open_loops``, the ONE candidate set the store
        writer and the ``resolve_open_loop`` tool already share: journal and
        captured loops merged, split into items, age-capped, and — the part
        that matters here — minus everything in the resolved ledger.

        Returns the item dicts the rest of this detector reads (``text`` /
        ``category`` / ``source_date``). Fail-open: an unreadable store yields
        no candidates rather than raising into the heartbeat.

        **Why not the captured ledger (2026-09-21).** This read used
        ``load_captured_loops`` — the RAW ledger, which a resolution never
        edits (it tombstones a key in a separate file). So approving a
        proposal resolved its loop and the very next scan filed it again:
        measured on the owner's vault, a birthday approved five times and two
        other items twice each, every approval recording ``loop_resolved:
        true``. ``skip_if_pending`` could not help — it only guards a
        proposal while it is pending, and approval consumes it. A detector
        that proposes an item the user no longer sees on the list is the
        list/detail split the 2026-09-14 rule forbids: act on the list the
        store renders, never a second derivation of it.

        **Never re-derive this read.** The captured ledger is a JSON sidecar
        that ``open_loops`` reads by direct file I/O; the first cut here
        re-implemented it as ``json.loads(self._vault.read(path))``, but
        ``VaultReader.read`` returns a ``VaultDocument``, not text. That raised
        ``TypeError`` on EVERY heartbeat straight into the fail-open ``except``
        below, so the detector saw zero loops and could never file a
        calendar-promotion proposal — a Rule 21 silent gap, visible only as a
        DEBUG line (measured 2026-09-10). ``load_captured_loops`` is the one
        reader of that file and already handles a missing file, malformed
        JSON, and bad individual rows.
        """
        try:
            from agntspace.infra.timezone import local_today
            from agntspace.memory.open_loops import (
                current_open_loops,
                load_curation_config,
                load_intent_cues,
            )

            if self._vault is None:
                return []
            # Configs come from the VAULT copy (vault_root), exactly as the
            # resolve tool loads them — two callers on two config copies would
            # derive two different lists from one ledger.
            root = str(self._vault_dir or "")
            _entries, loops, _raw, _icfg = current_open_loops(
                self._vault,
                load_intent_cues(root),
                curation_cfg=load_curation_config(root),
                vault_root=root,
                today_date=local_today(),
            )
            return [
                {
                    "text": loop.text,
                    "category": loop.category,
                    "source_date": loop.source_date,
                    "source_line": loop.source_line,
                }
                for loop in loops
                if loop.text
            ]
        except Exception:
            log.debug("calendar-promotion: open-loop store unreadable", exc_info=True)
            return []

    async def _classify(self, loops: list[dict]) -> list[dict]:
        """Ask the model which loops are date-bound. Returns verdict dicts.

        The engine enforces the CONTRACT (json array, required keys, no
        invented dates); the model supplies the language judgment. Any failure
        yields an empty list — the loops stay exactly where they are, which is
        the correct degraded state.
        """
        if self._llm is None or not loops:
            return []
        prompt = self.classifier_prompt
        if not prompt:
            log.info(
                "calendar-promotion: no classifier_prompt in skill config; skipping "
                "(the prompt is strategy and lives in YAML, not here)",
            )
            return []
        listing = "\n".join(
            f"{i + 1}. {str(loop.get('text') or '')[:300]}"
            f"  [captured {loop.get('source_date') or 'unknown'}]"
            for i, loop in enumerate(loops)
        )
        # The user's-timezone today, not the OS zone: the classifier resolves
        # "today is X's birthday" against this date, so a UTC-vs-local slip
        # would date the recurring event one day off — forever.
        from agntspace.infra.timezone import local_today
        from agntspace.llm.base import Message

        # The provider contract is complete(messages=[Message(...)]) -> LLMResponse.
        # This call passed a bare STRING until 2026-07-27, which raises
        # AttributeError ('str' object has no attribute 'role') inside
        # _build_messages — swallowed by the except below into a warning, so
        # every pass returned [] and the detector reported "no date-bound
        # loops" forever. The unit test's double was `complete(self, _prompt:
        # str) -> str`, i.e. looser than the real callee, so the suite
        # validated the bug (lesson: stub-signature-diverges-from-real-callee).
        try:
            response = await self._llm.complete(
                messages=[Message(
                    role="user",
                    content=f"{prompt}\n\nTODAY IS: {local_today()}\n\nITEMS:\n{listing}",
                )],
            )
        except Exception:
            log.warning("calendar-promotion: classifier call failed", exc_info=True)
            return []
        return self._parse_verdicts(str(getattr(response, "content", "") or ""))

    @staticmethod
    def _parse_verdicts(raw: str) -> list[dict]:
        """Extract the verdict array from a model response.

        Tolerates a fenced block or surrounding prose — the model is asked for
        bare JSON, but a rejected response would strand the loops forever, so
        the parse is forgiving about wrapping while strict about shape.
        """
        text = (raw or "").strip()
        if not text:
            return []
        if "```" in text:
            chunks = text.split("```")
            for chunk in chunks:
                candidate = chunk.strip()
                if candidate.startswith("json"):
                    candidate = candidate[4:].strip()
                if candidate.startswith("["):
                    text = candidate
                    break
        start, end = text.find("["), text.rfind("]")
        if start == -1 or end <= start:
            return []
        try:
            parsed = json.loads(text[start : end + 1])
        except (TypeError, ValueError):
            return []
        if not isinstance(parsed, list):
            return []
        out: list[dict] = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            if not all(k in item for k in _REQUIRED_KEYS):
                continue
            if not item.get("is_date_bound"):
                continue
            out.append(item)
        return out

    async def detect_and_propose(self) -> dict:
        """One scan. Never raises; returns a report dict."""
        report: dict[str, Any] = {
            "loops_examined": 0,
            "date_bound_found": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "skipped_no_date": 0,
            "capped": 0,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        # The classification prompt lists open loops, which are journal
        # lines. Not sent to a cloud model when the journal is gated.
        from agntspace.security.gated_sources import may_send  # noqa: PLC0415
        if not may_send(getattr(self, "_contract", None), "journal"):
            report["withheld"] = "journal"
            return report
        try:
            loops = self._load_open_loops()[: self.max_loops_examined]
            report["loops_examined"] = len(loops)
            if not loops:
                return report

            verdicts = await self._classify(loops)
            report["date_bound_found"] = len(verdicts)
            if not verdicts:
                return report

            existing_ids = set()
            if self.skip_if_pending:
                existing_ids = {
                    p.proposal_id for p in list_pending(self._vault_dir, _KIND)
                }

            written = 0
            for verdict in verdicts:
                text = str(verdict.get("text") or "").strip()
                if not text:
                    continue
                start = str(verdict.get("date") or "").strip()
                # Rule 16: a proposal without a real date is not actionable,
                # and guessing one would put a fabricated date in front of the
                # user wearing the agent's confidence. Skip instead.
                if not _is_iso_date(start):
                    report["skipped_no_date"] += 1
                    continue
                if self.skip_if_pending and stable_proposal_id(_KIND, text) in existing_ids:
                    report["skipped_dedup"] += 1
                    continue
                if written >= self.max_proposals_per_cycle:
                    report["capped"] += 1
                    continue

                person = str(verdict.get("person") or "").strip()
                kind = str(verdict.get("kind") or "").strip().lower()
                rrule = str(verdict.get("rrule") or "").strip().upper()
                summary = str(verdict.get("summary") or "").strip() or text[:120]

                proposal, err = write_proposal(
                    self._vault_dir, _KIND,
                    target=text,
                    title=f"Put '{summary}' on the calendar ({start})",
                    description=(
                        f"This is on your follow-up list but has no date attached: "
                        f'"{text}". An open loop stores no date and never repeats, so '
                        f"it can only be surfaced by you asking for it — and it is "
                        f"eventually dropped as stale. Approving creates a real "
                        f"calendar entry"
                        + (" that repeats yearly" if rrule == "FREQ=YEARLY" else "")
                        + " with reminders."
                    ),
                    rationale=(
                        "Rule 21: the agent observed a date-bound request stored in "
                        "a substrate that cannot express dates. Surfaced as a "
                        "proposal rather than left to expire silently."
                    ),
                    proposed_by="calendar-promotion-detector",
                    payload={
                        "loop_text": text,
                        "summary": summary,
                        "start": start,
                        "rrule": rrule,
                        "person": person,
                        "kind": kind,
                        "category": kind if kind in ("birthday", "anniversary") else "",
                    },
                )
                if proposal is None:
                    log.debug("calendar-promotion: write failed for %r: %s", text, err)
                    continue
                written += 1
                self._log_proposed(summary, start)

            report["proposals_written"] = written
            return report
        except Exception:
            log.exception("calendar-promotion detector scan failed")
            report["error"] = "scan_failed"
            return report

    def _log_proposed(self, summary: str, start: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent",
                action="calendar_promotion_proposed",
                summary=f"Proposed putting '{summary}' on the calendar ({start})",
                details={"summary": summary, "start": start},
                importance="medium",
            )
        except Exception:
            log.debug("calendar-promotion: activity log failed", exc_info=True)


async def approve_calendar_promotion_proposal(
    vault_dir,
    proposal_id: str,
    *,
    calendar_service: Any = None,
    calendar_store: Any = None,
    activity: Any = None,
    writer: Any = None,
    vault_reader: Any = None,
    overrides: dict | None = None,
) -> tuple[bool, str, dict]:
    """Turn an approved proposal into a real calendar entry.

    Returns ``(ok, message, result)``. Two paths, deliberately:

    - a **person date** (birthday / anniversary) goes through
      ``CalendarService.record_person_date``, so it lands as BOTH a graph fact
      and a yearly event — the same single call site the agent tool and the
      HTTP route use (Rule 25 shared-path). Approving here must not produce a
      thinner result than asking the agent directly would.
    - anything else becomes a normal event via ``create_agent_event``.

    On success the originating open loop is RESOLVED, so the same request can
    never be proposed twice, and the follow-up list stops carrying an entry the
    calendar now owns.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}

    payload = dict(getattr(proposal, "payload", None) or {})
    payload.update({k: v for k, v in (overrides or {}).items() if v})

    start = str(payload.get("start") or "").strip()
    if not _is_iso_date(start):
        return False, "proposal has no usable date", {}
    summary = str(payload.get("summary") or "").strip() or "Untitled event"
    person = str(payload.get("person") or "").strip()
    kind = str(payload.get("kind") or "").strip().lower()
    rrule = str(payload.get("rrule") or "").strip().upper()
    loop_text = str(payload.get("loop_text") or "").strip()

    result: dict[str, Any] = {}
    try:
        if person and kind in ("birthday", "anniversary") and calendar_service is not None:
            result = await calendar_service.record_person_date(
                person=person, date_iso=start, kind=kind,
                authority="explicit", source="user",
            )
        elif calendar_store is not None:
            row = await calendar_store.create_agent_event(
                summary=summary, start=start, rrule=rrule,
                category=str(payload.get("category") or ""),
                description=(
                    f"Promoted from your follow-up list: {loop_text}" if loop_text else ""
                ),
                source="user",
            )
            result = {
                "event_id": row.get("event_id", ""),
                "summary": row.get("summary", ""),
                "start": row.get("start", ""),
                "rrule": row.get("rrule", ""),
            }
        else:
            return False, "calendar unavailable", {}
    except ValueError as exc:
        return False, str(exc), {}
    except Exception:
        log.exception("calendar-promotion approve failed for %s", proposal_id)
        return False, "calendar write failed", {}

    # Resolve the loop LAST — only once the calendar genuinely owns it, so a
    # failed write can never leave the request with no home at all. Resolution
    # is a tombstoned KEY (the same mechanism resolve_open_loop uses), not a
    # deletion, so the entry can't be re-captured from an old journal line.
    if loop_text and writer is not None:
        try:
            from agntspace.memory.open_loops import add_resolved_keys, loop_key

            add_resolved_keys(writer, [loop_key(loop_text)], vault_reader=vault_reader)
            result["loop_resolved"] = True
        except Exception:
            log.debug("calendar-promotion: loop resolve failed", exc_info=True)
            result["loop_resolved"] = False

    reject_proposal(vault_dir, _KIND, proposal_id)  # consume on success
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="calendar_promotion_approved",
                summary=f"Promoted '{summary}' from the follow-up list to the calendar",
                details={"proposal_id": proposal_id, **result},
                importance="medium",
            )
        except Exception:
            log.debug("calendar-promotion: approve activity log failed", exc_info=True)
    return True, summary, result


def _is_iso_date(value: str) -> bool:
    """True for a real ``YYYY-MM-DD``. Rejects anything else, including the
    model's occasional "next Tuesday" — the engine never resolves prose to a
    date, because a wrong guess becomes a yearly reminder."""
    try:
        date.fromisoformat((value or "")[:10])
    except (TypeError, ValueError):
        return False
    return len(value.strip()) >= 10
