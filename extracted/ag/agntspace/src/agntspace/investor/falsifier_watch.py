"""Rule 21 eyes for the decision journal: a tripped falsifier finds the user.

**The gap this closes.** A structured falsifier is evaluated by the verdict
engine only when someone OPENS that instrument's page. So a threshold could sit
breached for months while every surface reported it correctly — to nobody. The
check existed; the watching did not. And a falsifier the user has to remember
to go and look at is checked exactly as often as one they never wrote, which is
the entire thing it was supposed to fix.

Two shapes are filed, and they are deliberately different:

* **A breach** — a `metric comparator threshold` that the latest stored report
  fails. One proposal per falsifier, because each is a distinct decision the
  user wrote down in advance and now has to face.
* **Overdue reviews** — the PROSE falsifiers, which no arithmetic can settle.
  BATCHED into one proposal, because "four are overdue" is a single act of
  housekeeping and four cards for it is the flooding that turns an inbox into
  wallpaper.

**Approval never sells anything and never marks the falsifier tripped.** It
opens the instrument so the user decides — the falsifier says the thesis is
broken, and whether that means exit, trim, or "I still hold anyway" is a
judgement the journal exists to record rather than to pre-empt.

Deterministic throughout: comparator arithmetic over a stored report. No LLM —
the judgement happened when the user wrote the threshold down. And it never
fetches, so a scheduled scan cannot quietly spend a metered quota.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any, Final

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

if TYPE_CHECKING:
    from pathlib import Path

log = logging.getLogger(__name__)

__all__ = ["FalsifierWatchDetector"]

_KIND: Final[str] = "falsifier-breach"

# Same closed set the verdict engine uses. Duplicated deliberately rather than
# imported: if the two ever disagree, the page and the watcher would reach
# different conclusions about the same falsifier, so the pair is pinned by a
# test instead of by a shared mutable.
_COMPARATORS: Final[dict[str, Any]] = {  # arch:deterministic — operator vocabulary
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}


def _dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, ArithmeticError):
        return None


def _days_since(stamp: str, today: str) -> int | None:
    try:
        return (date.fromisoformat(today[:10]) - date.fromisoformat(stamp[:10])).days
    except (ValueError, TypeError):
        return None


class FalsifierWatchDetector:
    """Scans open falsifiers against stored fundamentals. Never raises."""

    def __init__(
        self,
        *,
        vault_dir: Path,
        thesis_store: Any,
        ledger: Any,
        fundamentals_reader: Any = None,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._thesis = thesis_store
        self._ledger = ledger
        # A callable `(symbol) -> {"as_of", "metrics"}` or None. Injected so the
        # scan reads whatever the product already stored without this module
        # knowing how fundamentals are obtained.
        self._fundamentals = fundamentals_reader
        self._config = config or {}
        self._activity = None  # set by main.py wiring

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    async def detect_and_propose(self, *, as_of: str = "") -> dict:
        """One scan. Returns an honest report; never raises."""
        report: dict[str, Any] = {
            "falsifiers_seen": 0,
            "breaches": 0,
            "overdue": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "skipped_unmeasurable": 0,
            "skipped_stale_report": 0,
            "capped": 0,
        }
        if not self.enabled:
            report["disabled"] = True
            return report

        try:
            today = as_of or datetime.now(UTC).date().isoformat()
            breach_cfg = dict(self._config.get("breach") or {})
            overdue_cfg = dict(self._config.get("overdue") or {})
            statuses = set(breach_cfg.get("statuses_evaluated") or ["open"])
            max_age = int(breach_cfg.get("max_report_age_days") or 400)

            theses = (await self._thesis.list_theses(limit=500)).get("items") or []
            labels = await self._labels()

            breaches: list[dict] = []
            overdue: list[dict] = []

            for thesis in theses:
                # A closed or falsified thesis has already had its answer; its
                # falsifiers are history, not a live watch.
                if str(getattr(thesis, "status", "")) != "active":
                    continue
                thesis_id = getattr(thesis, "thesis_id", "")
                instrument_id = getattr(thesis, "instrument_id", "")
                name = labels.get(instrument_id, instrument_id)

                rows = await self._thesis.list_falsifiers(thesis_id=thesis_id)
                for fal in rows:
                    report["falsifiers_seen"] += 1
                    if str(getattr(fal, "status", "open")) not in statuses:
                        continue

                    hit = await self._evaluate(
                        fal, instrument_id=instrument_id, today=today,
                        max_age=max_age, report=report,
                    )
                    if hit:
                        hit.update(instrument_id=instrument_id, name=name,
                                   thesis_id=thesis_id)
                        breaches.append(hit)
                        continue

                    if overdue_cfg.get("enabled", True):
                        due = self._overdue(fal, today=today,
                                            grace=int(overdue_cfg.get("grace_days") or 14))
                        if due:
                            due.update(name=name, instrument_id=instrument_id)
                            overdue.append(due)

            report["breaches"] = len(breaches)
            report["overdue"] = len(overdue)

            existing = set()
            if self.skip_if_pending:
                existing = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}

            cap = int(self._config.get("max_per_run") or 8)
            written = self._file_breaches(breaches, existing, cap, report, today)
            if overdue and overdue_cfg.get("batch", True):
                written += self._file_overdue(overdue, existing, report, today)
            report["proposals_written"] = written

        except Exception:  # noqa: BLE001 — a detector must never take down the cycle
            log.warning("falsifier watch: scan failed", exc_info=True)
            report["error"] = "scan_failed"
        return report

    # ── evaluation ───────────────────────────────────────────────────────

    async def _evaluate(
        self, fal: Any, *, instrument_id: str, today: str, max_age: int,
        report: dict,
    ) -> dict | None:
        """Is this falsifier's threshold breached by the latest stored report?"""
        metric = str(getattr(fal, "metric", "") or "")
        comparator = str(getattr(fal, "comparator", "") or "")
        threshold = _dec(getattr(fal, "threshold", ""))
        if not metric or comparator not in _COMPARATORS or threshold is None:
            return None  # prose falsifier — handled by the overdue path

        data = await self._read_fundamentals(instrument_id)
        if not data:
            # NOT a pass. We simply could not look, and saying nothing is right
            # — but it is counted, so a book where nothing is ever checked shows
            # up in the report rather than looking like a clean bill of health.
            report["skipped_unmeasurable"] += 1
            return None

        as_of = str(data.get("as_of") or "")
        age = _days_since(as_of, today) if as_of else None
        if age is None or age > max_age:
            # A figure may be true and simply ancient. Waking someone over a
            # two-year-old filing is worse than silence; the page still shows
            # the breach with its date when they look.
            report["skipped_stale_report"] += 1
            return None

        measured = _dec((data.get("metrics") or {}).get(metric))
        if measured is None:
            report["skipped_unmeasurable"] += 1
            return None
        if not _COMPARATORS[comparator](measured, threshold):
            return None

        return {
            "falsifier_id": getattr(fal, "falsifier_id", ""),
            "statement": getattr(fal, "statement", ""),
            "metric": metric,
            "comparator": comparator,
            "threshold": str(threshold),
            "measured": str(measured),
            "as_of": as_of,
            "author": getattr(fal, "author", "user"),
        }

    def _overdue(self, fal: Any, *, today: str, grace: int) -> dict | None:
        cadence = int(getattr(fal, "cadence_days", 0) or 0)
        if not cadence:
            return None
        last = str(getattr(fal, "last_checked", "") or "")
        if not last:
            # Never checked at all. Dated from creation so a falsifier written
            # yesterday is not instantly overdue.
            last = str(getattr(fal, "created_at", "") or "")[:10]
            if not last:
                return None
        age = _days_since(last, today)
        if age is None or age <= cadence + grace:
            return None
        return {
            "falsifier_id": getattr(fal, "falsifier_id", ""),
            "statement": getattr(fal, "statement", ""),
            "last_checked": last,
            "overdue_days": age - cadence,
        }

    # ── filing ───────────────────────────────────────────────────────────

    def _file_breaches(
        self, breaches: list[dict], existing: set, cap: int, report: dict,
        today: str,
    ) -> int:
        # Worst first: a breach against a fresher report is more actionable.
        breaches.sort(key=lambda b: b.get("as_of", ""), reverse=True)
        if len(breaches) > cap:
            report["capped"] = len(breaches) - cap
            breaches = breaches[:cap]

        written = 0
        for b in breaches:
            pid = stable_proposal_id(_KIND, b["falsifier_id"])
            if pid in existing:
                report["skipped_dedup"] += 1
                continue
            try:
                _, err = write_proposal(
                    self._vault_dir,
                    _KIND,
                    target=b["falsifier_id"],
                    title=f"{b['name']}: a falsifier you set has tripped",
                    description=(
                        f"{b['metric']} {b['comparator']} {b['threshold']} — "
                        f"measured {b['measured']} ({b['as_of']})"
                    ),
                    rationale=(
                        f"You wrote: \"{b['statement']}\" "
                        f"({b['metric']} {b['comparator']} {b['threshold']}). "
                        f"Measured {b['measured']} in the report dated {b['as_of']}.\n\n"
                        "This does not mean sell. It means the reason you gave "
                        "for holding this no longer survives its own test, and "
                        "that is a decision for you rather than for the system."
                    ),
                    payload=b,
                )
                if err:
                    log.warning("falsifier watch: write refused: %s", err)
                    continue
                written += 1
            except Exception:  # noqa: BLE001 — one bad write must not stop the rest
                log.warning("falsifier watch: write failed for %s", pid, exc_info=True)
        return written

    def _file_overdue(
        self, overdue: list[dict], existing: set, report: dict, today: str,
    ) -> int:
        # ONE proposal for the lot. Keyed on the date so last month's batch does
        # not suppress this month's, but re-running today does.
        pid = stable_proposal_id(_KIND, f"overdue:{today}")
        if pid in existing:
            report["skipped_dedup"] += 1
            return 0
        names = sorted({o["name"] for o in overdue})
        lines = "\n".join(
            f"- {o['name']}: \"{o['statement']}\" — {o['overdue_days']} days overdue"
            for o in sorted(overdue, key=lambda o: -o["overdue_days"])[:12]
        )
        try:
            _, err = write_proposal(
                self._vault_dir,
                _KIND,
                target=f"overdue:{today}",
                title=(
                    f"{len(overdue)} falsifier(s) are overdue for review"
                    + (f" — {', '.join(names[:3])}" if names else "")
                ),
                description=f"{len(overdue)} prose falsifier(s) past their cadence",
                rationale=(
                    "These are the checks no arithmetic can settle, which is "
                    "why you set a cadence for them:\n\n" + lines + "\n\n"
                    "A cadence nobody is reminded of is a note, not a schedule."
                ),
                payload={"overdue": overdue, "as_of": today},
            )
            if err:
                log.warning("falsifier watch: overdue write refused: %s", err)
                return 0
            return 1
        except Exception:  # noqa: BLE001
            log.warning("falsifier watch: overdue write failed", exc_info=True)
            return 0

    # ── reads ────────────────────────────────────────────────────────────

    async def _read_fundamentals(self, instrument_id: str) -> dict | None:
        if self._fundamentals is None:
            return None
        try:
            return await self._fundamentals(instrument_id)
        except Exception:  # noqa: BLE001
            log.debug("falsifier watch: fundamentals read failed", exc_info=True)
            return None

    async def _labels(self) -> dict[str, str]:
        """The SAME labels the page and the agent use (Rule 25).

        Without this every proposal is titled `ins_d08f9904e2d0`, which names
        nothing the user recognises.
        """
        try:
            from agntspace.investor.summary import _instrument_labels  # noqa: PLC0415

            return await _instrument_labels(self._ledger)
        except Exception:  # noqa: BLE001 — an id beats an invented name
            log.debug("falsifier watch: labels unavailable", exc_info=True)
            return {}
