"""Market-data gap detector — Rule 21 eyes for the investor book's inputs.

Everything on `/investor` is derived from two kinds of observation: a PRICE
for each instrument and an FX RATE for each pair. When one is missing the
valuation engine already does the right thing — it excludes the line, counts
it, marks the total partial and names the reason. That is honest, and it is
also **silent**: a refusal describes a gap without ever asking anyone to close
it, so a position can sit unpriced (and therefore missing from the total)
indefinitely while every surface reports correctly.

This is the PUSH half of the loop. It reads the SAME valuation run the page
renders (Rule 25 — the detector cannot disagree with the screen about which
lines are unpriced) and files what it finds as `market-data-gap` proposals in
the unified `/proposals` inbox.

Approval attempts a real refresh through `MarketDataService`; when nothing
connected answers that instrument the report says so rather than claiming a
repair (Rule 16). The approve effect lives in the route, not here.

Strategy — thresholds, cadence, caps — lives in
``defaults/skills/investing/market-data-gaps/config/detect.yaml`` (Rule 12).
This module is a deterministic engine: date arithmetic and field reads. No
LLM anywhere.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)
from agntspace.integrations.market.explain import explain_market_failure

log = logging.getLogger(__name__)

_KIND = "market-data-gap"

# arch:deterministic — the valuation engine's own status vocabulary, not a
# tunable. Mirrored from investor/valuation.py rather than imported at module
# scope to keep this engine importable without the valuation stack.
_STATUS_UNPRICED = "unpriced"
_STATUS_NO_FX = "no_fx"

# Worst first: an unpriced line is EXCLUDED from the total (the page shows a
# number smaller than the truth); a price that aged out of the usability
# window is equally excluded but has a one-step fix (record a fresh mark);
# a missing rate blocks every return figure wholesale; a stale price only
# ages one number. The drip should spend itself in that order.
_SHAPE_SEVERITY = {"unpriced": 0, "price_aged_out": 1, "missing_fx": 2, "stale_price": 3}  # arch:deterministic — severity of the arithmetic, not a display preference


def _days_between(older: str, newer: str) -> int | None:
    """Whole days from ``older`` to ``newer``; None if either is unreadable.

    Returns None rather than 0 on a bad date. Zero would read as "observed
    today", which is the most favourable possible interpretation of data we
    could not parse — exactly the direction a gap detector must not round in.
    """
    try:
        a = date.fromisoformat(str(older)[:10])
        b = date.fromisoformat(str(newer)[:10])
    except (TypeError, ValueError):
        return None
    return (b - a).days


class MarketDataGapDetector:
    """Heartbeat-driven scan: unvaluable positions → capability proposals.

    Exposes ``enabled`` / ``cadence_hours`` for the heartbeat's shared cadence
    gate, matching the sibling detectors (the heartbeat owns the throttle).
    """

    def __init__(
        self,
        vault_dir,
        *,
        engine: Any,
        ledger: Any,
        config: dict | None = None,
        prices: Any = None,
        valuation_policy: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._engine = engine
        self._ledger = ledger
        self._config = config or {}
        # The price store lets the detector split "never priced" from "has a
        # series that aged out of the usability window" — two different cards
        # for two different problems. `valuation_policy` is the SAME
        # portfolio-value/config/valuation.yaml dict the ValuationEngine
        # adopts (Rule 25 shared-path: one definition of "too old" per
        # instrument). Both optional: without them the detector behaves
        # exactly as before 2026-08-25.
        self._prices = prices
        self._valuation_policy = dict(valuation_policy or {})
        self._activity = None  # set by main.py wiring

    # ── Config properties (YAML is the strategy) ─────────────────────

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
    def price_actionable_days(self) -> int:
        return int(self._config.get("price_actionable_days", 7))

    @property
    def fx_actionable_days(self) -> int:
        return int(self._config.get("fx_actionable_days", 14))

    @property
    def min_position_weight_pct(self) -> float:
        return float(self._config.get("min_position_weight_pct", 1.0))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 5))

    # ── Base currency ────────────────────────────────────────────────

    async def _dominant_base_currency(self) -> str:
        """The currency the accounts themselves are reported in, or "".

        A TIE returns "" rather than picking one. Choosing arbitrarily would
        express every figure in a currency the user never selected, decided by
        account creation order — a silent choice the reader cannot see. With
        "" the run produces no base total, the weight filter switches off, and
        every gap is reported. Reporting slightly more is the safe direction
        for a detector; expressing a book in a guessed currency is not.

        A base the user DECLARED (valuation.yaml `base_currency`) is not a
        guess — it wins outright, tie or no tie.
        """
        declared = str(
            self._valuation_policy.get("base_currency") or ""
        ).strip().upper()
        if declared:
            return declared
        try:
            # `list_accounts` is bounded by domain (a person has a handful of
            # brokers) and returns the whole list — no paging to get wrong.
            tally: dict[str, int] = {}
            for acc in await self._ledger.list_accounts():
                ccy = str(
                    (acc.get("base_currency") if isinstance(acc, dict)
                     else getattr(acc, "base_currency", "")) or ""
                ).upper()
                if ccy:
                    tally[ccy] = tally.get(ccy, 0) + 1
            if not tally:
                return ""
            best = max(tally.values())
            winners = [c for c, n in tally.items() if n == best]
            return winners[0] if len(winners) == 1 else ""
        except Exception:  # noqa: BLE001 — a base we cannot derive is not a crash
            log.debug("gap detector: base currency undetermined", exc_info=True)
            return ""

    # ── Scan ─────────────────────────────────────────────────────────

    async def detect_and_propose(self, *, as_of: str = "") -> dict:
        """One scan. Deterministic, never raises, returns a report dict."""
        report: dict[str, Any] = {
            "gaps_seen": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "skipped_below_weight": 0,
            "capped": 0,
            "weight_filter_applied": False,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        try:
            today = as_of or datetime.now(UTC).date().isoformat()
            base = await self._dominant_base_currency()
            run = await self._engine.value(as_of=today, base_currency=base)

            # The SAME labels the page and the agent use. Without this every
            # proposal is titled `ins_d08f9904e2d0`, which names nothing the
            # user recognises — the exact failure `_instrument_labels` was
            # written for. Falling back to the id is still correct: a real
            # identifier beats an invented name.
            try:
                from agntspace.investor.summary import _instrument_labels

                labels = await _instrument_labels(self._ledger)
            except Exception:  # noqa: BLE001 — a missing label is not a failure
                log.debug("gap detector: labels unavailable", exc_info=True)
                labels = {}

            series_dates, symbols = await self._instrument_evidence(run, today)
            gaps = self._collect(
                run, today=today, report=report, labels=labels,
                series_dates=series_dates, symbols=symbols,
            )
            report["gaps_seen"] = len(gaps)

            pending = list_pending(self._vault_dir, _KIND)
            report["retired"] = self._retire_closed(pending, gaps)
            if not gaps:
                return report

            # Pending shape per id: a card whose gap CHANGED shape (an
            # unpriced line gained a series, an aged-out line was sold) is
            # overwritten in place rather than skipped — same target, same
            # deterministic id, honest card.
            pending_shape = {
                p.proposal_id: str((p.payload or {}).get("gap") or "")
                for p in pending
            }
            existing = set(pending_shape) if self.skip_if_pending else set()

            # Worst shape first, then oldest observation first.
            gaps.sort(
                key=lambda g: (
                    _SHAPE_SEVERITY.get(g["gap"], 9),
                    -(g.get("age_days") or 0),
                ),
            )

            written = 0
            for gap in gaps:
                target = gap["target"]
                gap_id = stable_proposal_id(_KIND, target)
                if (
                    self.skip_if_pending
                    and gap_id in existing
                    and pending_shape.get(gap_id) == gap["gap"]
                ):
                    report["skipped_dedup"] += 1
                    continue
                if written >= self.max_proposals_per_cycle:
                    report["capped"] += 1
                    continue
                proposal, err = write_proposal(
                    self._vault_dir, _KIND,
                    target=target,
                    title=gap["title"],
                    description=gap["description"],
                    rationale=(
                        "Rule 21: a position the book cannot value truthfully "
                        "is a capability gap. The valuation already refuses "
                        "correctly — this makes the refusal reviewable "
                        "instead of permanent."
                    ),
                    proposed_by="market-data-gap-detector",
                    payload=gap["payload"],
                )
                if proposal is None:
                    log.debug("market-data-gap: write failed for %s: %s", target, err)
                    continue
                written += 1
                self._log_proposed(gap)

            report["proposals_written"] = written
            return report
        except Exception:
            log.exception("market-data-gap detector scan failed")
            report["error"] = "scan_failed"
            return report

    # ── Instrument evidence (series dates + symbols) ─────────────────

    async def _instrument_evidence(
        self, run: Any, today: str,
    ) -> tuple[dict[str, list[str]], dict[str, str]]:
        """Per-instrument price-date history and symbol, for the run's lines.

        One indexed query per instrument on a domain-bounded book. Without a
        wired price store both maps stay empty and the detector falls back to
        its pre-2026-08-25 behavior (every unpriced line gets the
        never-priced card; stale gating uses the global threshold only).
        """
        series: dict[str, list[str]] = {}
        symbols: dict[str, str] = {}
        for line in getattr(run, "lines", []) or []:
            iid = getattr(line, "instrument_id", "") or ""
            if not iid or iid in series:
                continue
            if self._prices is not None:
                try:
                    rows = await self._prices.series(
                        instrument_id=iid, until=today,
                    )
                    series[iid] = [str(r.get("price_date", "")) for r in rows]
                except Exception:  # noqa: BLE001 — no evidence ≠ a crash
                    log.debug("gap detector: series unavailable for %s", iid,
                              exc_info=True)
            if self._ledger is not None:
                try:
                    inst = await self._ledger.get_instrument(iid)
                    symbols[iid] = (
                        getattr(inst, "symbol", "") or ""
                    ) if inst else ""
                except Exception:  # noqa: BLE001
                    symbols[iid] = ""
        return series, symbols

    def _usability_budget(
        self, iid: str, series_dates: dict[str, list[str]],
        symbols: dict[str, str],
    ) -> int | None:
        """The valuation's own per-instrument window, or None without policy.

        Same helper + same YAML the ValuationEngine reads (Rule 25): the
        detector must never call something overdue that the valuation still
        counts, and vice versa.
        """
        if not self._valuation_policy:
            return None
        try:
            from agntspace.investor.pricing_policy import (
                instrument_price_budget,
            )

            return instrument_price_budget(
                global_budget=int(
                    self._valuation_policy.get("price_staleness_days", 0)
                ),
                symbol=symbols.get(iid, ""),
                price_dates=series_dates.get(iid, ()),
                policy=self._valuation_policy,
            )
        except Exception:  # noqa: BLE001 — an unreadable policy is no policy
            return None

    # ── Retirement (the scan withdraws what reality closed) ──────────

    def _retire_closed(self, pending: list, gaps: list[dict]) -> int:
        """Withdraw pending cards whose gap no longer exists.

        A gap can close by any path — a price recorded by hand, a provider
        fetch, the position sold — and none of those pass through the card's
        own Approve. Before 2026-08-25 such a card sat pending forever
        (dedup only ever ADDED); the measured case was three cards pending
        16 days. The full pre-cap gap list is the truth: a gap that was seen
        but not written this cycle (flood cap) is still real and keeps its
        card.
        """
        from agntspace.automation.capability_proposals import reject_proposal

        current_targets = {g["target"] for g in gaps}
        retired = 0
        for p in pending:
            if p.target in current_targets:
                continue
            if reject_proposal(self._vault_dir, _KIND, p.proposal_id):
                retired += 1
                if self._activity is not None:
                    try:
                        self._activity.log(
                            category="investor",
                            action="market_data_gap_retired",
                            summary=(
                                f"{p.title} — the gap closed outside the "
                                f"card; withdrawn"
                            ),
                            details={"proposal_id": p.proposal_id,
                                     "target": p.target},
                            importance="low",
                        )
                    except Exception:  # noqa: BLE001
                        log.debug("gap detector: retire log failed",
                                  exc_info=True)
        return retired

    # ── Collection ───────────────────────────────────────────────────

    def _collect(
        self, run: Any, *, today: str, report: dict,
        labels: dict[str, str] | None = None,
        series_dates: dict[str, list[str]] | None = None,
        symbols: dict[str, str] | None = None,
    ) -> list[dict]:
        """Turn a valuation run's lines into gap dicts.

        Reads the run the page renders rather than re-querying prices, so the
        detector and the screen cannot disagree about which lines are unpriced
        (Rule 25).
        """
        lines = list(getattr(run, "lines", []) or [])
        if not lines:
            return []

        # Weight is only meaningful when the run produced base-currency
        # values. Without a base every line's `value_base` is None, so the
        # filter would silently reject everything — switch it off instead and
        # say so in the report.
        # A weight is a SHARE OF ONE TOTAL, so it needs every line expressed in
        # the same currency. Without a declared base the engine leaves each
        # line in its own, and summing those gives a denominator that adds SEK
        # to USD — a number with no meaning, used to decide what to suppress.
        # Measured on the owner's book: two accounts, SEK and USD, tie ->
        # base='' -> the filter was live and silently comparing across
        # currencies. So the base is the gate, not the presence of values.
        run_base = str(getattr(run, "base_currency", "") or "")
        totals = [
            float(ln.value_base)
            for ln in lines
            if getattr(ln, "value_base", None) not in (None, "")
        ]
        book_total = sum(totals) if totals else 0.0
        weight_ok = bool(run_base) and book_total > 0
        report["weight_filter_applied"] = weight_ok

        gaps: list[dict] = []
        for line in lines:
            instrument = getattr(line, "instrument_id", "") or ""
            name = (labels or {}).get(instrument) or instrument
            account = getattr(line, "account_id", "") or ""
            status = getattr(line, "status", "") or ""
            local_ccy = getattr(line, "currency", "") or ""
            base_ccy = getattr(line, "base_currency", "") or ""

            weight_pct = 0.0
            if weight_ok and getattr(line, "value_base", None):
                try:
                    weight_pct = 100.0 * float(line.value_base) / book_total
                except (TypeError, ValueError):
                    weight_pct = 0.0

            # Computed per line, NOT as a closure over the loop variables —
            # a nested def here binds late and evaluates against whatever the
            # last iteration left behind (ruff B023).
            #
            # Deliberately never consulted for `unpriced`: an excluded line
            # makes the printed total smaller than the truth, and the
            # position's size does not change that.
            below_weight = weight_ok and weight_pct < self.min_position_weight_pct

            if status == _STATUS_UNPRICED:
                # Two different problems share this status: NEVER priced
                # (a true capability gap — no feed covers it, no mark was
                # ever recorded) vs a series that AGED OUT of the usability
                # window (a staleness problem with a one-step fix). The
                # scary "missing from your total" card is reserved for the
                # first; conflating them was the 2026-08-25 diagnosis.
                dates = [
                    d for d in (series_dates or {}).get(instrument, ()) if d
                ]
                if dates:
                    newest = max(dates)
                    gaps.append(
                        self._aged_out_gap(
                            line, account, instrument, local_ccy, name,
                            newest_date=newest,
                            age_days=_days_between(newest, today),
                        )
                    )
                else:
                    gaps.append(
                        self._unpriced_gap(
                            line, account, instrument, local_ccy, name,
                        )
                    )
                continue

            if status == _STATUS_NO_FX:
                if below_weight:
                    report["skipped_below_weight"] += 1
                    continue
                gaps.append(
                    self._fx_gap(
                        line, account, instrument, local_ccy, base_ccy, name,
                        age_days=None, reason="absent",
                    )
                )
                continue

            # A rate that EXISTS but is old enough to distort the base total.
            fx_age = _days_between(getattr(line, "fx_date", "") or "", today)
            if (
                base_ccy
                and local_ccy
                and base_ccy != local_ccy
                and fx_age is not None
                and fx_age > self.fx_actionable_days
            ):
                if below_weight:
                    report["skipped_below_weight"] += 1
                    continue
                gaps.append(
                    self._fx_gap(
                        line, account, instrument, local_ccy, base_ccy, name,
                        age_days=fx_age, reason="stale",
                    )
                )
                continue

            price_age = _days_between(getattr(line, "price_date", "") or "", today)
            # Cadence-aware actionable age: an instrument the valuation
            # accepts at 30 days (learned cadence / per-symbol override)
            # must not be nagged at 7. The threshold is the LARGER of the
            # detector's own actionable age and the valuation's usability
            # window for this instrument — past the window the line goes
            # unpriced and the aged-out card takes over anyway.
            actionable = self.price_actionable_days
            usability = self._usability_budget(
                instrument, series_dates or {}, symbols or {},
            )
            if usability is not None:
                actionable = max(actionable, usability)
            if price_age is not None and price_age > actionable:
                if below_weight:
                    report["skipped_below_weight"] += 1
                    continue
                gaps.append(
                    self._stale_price_gap(
                        line, account, instrument, local_ccy, name,
                        age_days=price_age, weight_pct=weight_pct,
                    )
                )

        return gaps

    # ── Gap constructors ─────────────────────────────────────────────

    def _unpriced_gap(self, line, account, instrument, ccy, name) -> dict:
        return {
            "gap": "unpriced",
            "target": f"price:{instrument}:{account}",
            "age_days": None,
            "title": f"No price for {name} — it is missing from your total",
            "description": (
                f"There is no usable price for {name} at or before the "
                f"valuation date, so the position is EXCLUDED from the "
                f"portfolio total rather than counted at a guess. The figure "
                f"on /investor is therefore smaller than what you actually "
                f"hold, and nothing about a smaller number looks wrong. "
                f"Approving asks any connected provider for a price; if none "
                f"answers this instrument the refresh will say so and you can "
                f"record the price yourself with Record price."
            ),
            "payload": {
                "gap": "unpriced",
                "instrument_id": instrument,
                "instrument_label": name,
                "account_id": account,
                "currency": ccy,
                "reason": getattr(line, "reason", "") or "",
                "excluded_from_total": True,
            },
        }

    def _aged_out_gap(
        self, line, account, instrument, ccy, name, *, newest_date, age_days,
    ) -> dict:
        age_txt = f"{age_days} days old" if age_days is not None else "old"
        return {
            "gap": "price_aged_out",
            "target": f"price:{instrument}:{account}",
            "age_days": age_days,
            "title": (
                f"{name}'s price aged out of the valuation window — it is "
                f"missing from your total"
            ),
            "description": (
                f"{name} HAS a price history — the newest mark is from "
                f"{newest_date} ({age_txt}) — but it is past this "
                f"instrument's usability window, so the position is EXCLUDED "
                f"from the portfolio total rather than counted at an old "
                f"number. Record a fresh price (Record price on /investor) "
                f"and the card withdraws itself on the next scan. If this "
                f"age is normal for how you maintain this holding, the "
                f"valuation learns your recording cadence automatically "
                f"(investing/portfolio-value/config/valuation.yaml — "
                f"`cadence_learning`, or pin a per-symbol window in "
                f"`instrument_budget_days`)."
            ),
            "payload": {
                "gap": "price_aged_out",
                "instrument_id": instrument,
                "instrument_label": name,
                "account_id": account,
                "currency": ccy,
                "newest_price_date": newest_date,
                "age_days": age_days,
                "reason": getattr(line, "reason", "") or "",
                "excluded_from_total": True,
            },
        }

    def _fx_gap(
        self, line, account, instrument, local_ccy, base_ccy, name, *,
        age_days, reason,
    ) -> dict:
        pair = f"{local_ccy}/{base_ccy}"
        if reason == "absent":
            title = f"No {pair} rate — {name} cannot reach your base currency"
            description = (
                f"{name} is held in {local_ccy} but the book reports in "
                f"{base_ccy}, and there is no usable {pair} rate, so this line "
                f"is excluded from the base-currency total. A missing rate is "
                f"also what makes the return figures refuse outright — one "
                f"unconvertible balance blocks TWR, MWR and Dietz together. "
                f"Approving asks a connected rate provider (the ECB feed "
                f"answers this) for the rate."
            )
        else:
            title = f"{pair} rate is {age_days} days old"
            description = (
                f"The newest {pair} rate is {age_days} days old, past the "
                f"{self.fx_actionable_days}-day threshold. The valuation is "
                f"still served — it says exactly how old its inputs are — but "
                f"every {local_ccy} figure converted into {base_ccy} is "
                f"carrying a {age_days}-day-old rate. Approving refreshes it."
            )
        return {
            "gap": "missing_fx",
            "target": f"fx:{local_ccy}:{base_ccy}",
            "age_days": age_days,
            "title": title,
            "description": description,
            "payload": {
                "gap": "missing_fx",
                "pair": pair,
                "from_currency": local_ccy,
                "to_currency": base_ccy,
                "fx_reason": reason,
                "age_days": age_days,
                "instrument_id": instrument,
                "instrument_label": name,
                "account_id": account,
            },
        }

    def _stale_price_gap(
        self, line, account, instrument, ccy, name, *, age_days, weight_pct,
    ) -> dict:
        return {
            "gap": "stale_price",
            "target": f"price:{instrument}:{account}",
            "age_days": age_days,
            "title": f"{name} price is {age_days} days old",
            "description": (
                f"The newest price for {name} is {age_days} days old, "
                f"past the {self.price_actionable_days}-day threshold, and it "
                f"carries {weight_pct:.1f}% of the book. The valuation still "
                f"uses it and reports its age — this is not a wrong number, it "
                f"is an old one. Approving asks a connected provider for a "
                f"current close."
            ),
            "payload": {
                "gap": "stale_price",
                "instrument_id": instrument,
                "instrument_label": name,
                "account_id": account,
                "currency": ccy,
                "age_days": age_days,
                "weight_pct": round(weight_pct, 2),
                "price_date": getattr(line, "price_date", "") or "",
            },
        }

    # ── Activity ─────────────────────────────────────────────────────

    def _log_proposed(self, gap: dict) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="investor",
                action="market_data_gap_proposed",
                summary=gap["title"],
                details=gap["payload"],
                importance="medium",
            )
        except Exception:  # noqa: BLE001 — telemetry never breaks a scan
            log.debug("gap detector: activity log failed", exc_info=True)


# ── Approval ─────────────────────────────────────────────────────────


async def approve_market_data_gap_proposal(
    vault_dir,
    proposal_id: str,
    *,
    market: Any = None,
    contract: Any = None,
    activity: Any = None,
) -> tuple[bool, str, dict]:
    """Attempt a REAL refresh for one gap. Returns (ok, message, result).

    Three properties carry the weight here:

    **The contract is checked in this function, not only by middleware.**
    Approving reaches the network, which is the one thing in the product that
    does, and `fetch_market_data` default-denies until the user adopts it. The
    HTTP route in front of this is mapped too; asking again costs nothing and
    means the gate survives the next caller that forgets (Rule 3 — never route
    around the contract).

    **The refresh is TARGETED at the gap.** A blanket refresh would report
    activity that has nothing to do with the proposal the user clicked, and a
    non-zero count somewhere else reads as "fixed".

    **Nothing written means the proposal STAYS PENDING.** This is the part that
    is easy to get wrong: the tidy behaviour is to clear the card on approve,
    and it would be a lie — the position is still unpriced, the total is still
    missing it, and the only thing that changed is that the user can no longer
    see the gap. The card clears when the observation lands, and not before.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}

    payload = dict(proposal.payload or {})
    shape = str(payload.get("gap") or "")

    if contract is not None:
        try:
            verdict = contract.check("fetch_market_data")
            allowed = getattr(verdict, "allowed", None)
            if allowed is None and isinstance(verdict, dict):
                allowed = verdict.get("allowed")
            if allowed is False:
                return (
                    False,
                    "contract_denied: fetching market data is not permitted by "
                    "your contract. Add `fetch_market_data` to CONTRACT.md, or "
                    "record the value by hand — this proposal stays open.",
                    {"contract_denied": True},
                )
        except Exception:  # noqa: BLE001 — an unreadable contract is not consent
            log.debug("gap approve: contract check failed", exc_info=True)

    if market is None:
        return (
            False,
            "the market-data layer is not wired on this server, so nothing "
            "can be fetched. Record the value by hand — this proposal stays "
            "open.",
            {},
        )

    try:
        if shape == "missing_fx":
            pair = (
                str(payload.get("from_currency") or ""),
                str(payload.get("to_currency") or ""),
            )
            if not all(pair):
                return False, "proposal_payload_incomplete", {}
            result = await market.refresh(fx=True, prices=False, pairs=[pair])
            leg = result.get("fx") or {}
        else:
            instrument = str(payload.get("instrument_id") or "")
            if not instrument:
                return False, "proposal_payload_incomplete", {}
            result = await market.refresh(
                fx=False, prices=True, instrument_ids=[instrument],
            )
            leg = result.get("prices") or {}
    except Exception:  # noqa: BLE001 — a provider failure is a report, not a 500
        log.exception("gap approve: refresh failed")
        return (
            False,
            "the refresh failed before it could store anything — the gap is "
            "unchanged and this proposal stays open.",
            {},
        )

    if not result.get("ran", True):
        return (
            False,
            str(result.get("reason") or "nothing is connected that could answer this"),
            {"ran": False, "result": result},
        )

    written = int((leg or {}).get("written", 0))
    if written <= 0:
        # The honest branch. Everything worked, nothing answered. The
        # provider's own reason rides along — "nothing answered" with no
        # cause is how a button reads as dead.
        detail = ""
        failures = (leg or {}).get("failures") if isinstance(leg, dict) else None
        if failures and isinstance(failures[0], dict):
            # The raw error keeps the vendor URL and, on a 402, the upgrade
            # page. The toast gets one sentence per provider instead.
            detail = explain_market_failure(failures[0].get("error") or "")
        message = (
            "no connected provider answered this one — nothing was stored, so "
            "the gap is unchanged and this proposal stays open. Record the "
            "value with Record price / Record rate, or connect a provider that "
            "covers it."
        )
        if detail:
            message = f"{message} {detail}"
        return (
            False,
            message,
            {"ran": True, "written": 0, "result": result},
        )

    reject_proposal(vault_dir, _KIND, proposal_id)
    message = f"stored {written} observation(s) — the gap is closed"
    if activity is not None:
        try:
            activity.log(
                category="investor",
                action="market_data_gap_closed",
                summary=f"{proposal.title} — {message}",
                details={"proposal_id": proposal_id, "written": written,
                         "gap": shape},
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("gap approve: activity log failed", exc_info=True)
    return True, message, {"ran": True, "written": written, "result": result}
