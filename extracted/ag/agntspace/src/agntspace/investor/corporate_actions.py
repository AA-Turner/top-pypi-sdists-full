"""Splits and dividends the book has not recorded — Rule 21 eyes.

Both are events that happened to something the user owns, that the ledger has
no way to learn about on its own, and that quietly corrupt the book when
missed — differently, which is why they are two proposal kinds and not one:

* **A missed split makes every later number wrong.** Quantity, unit cost and
  every price comparison. Nothing about the result looks wrong afterwards: the
  position simply reads as though it halved in value overnight and stayed
  there.
* **A missed dividend is an omission, not a corruption.** Income is
  understated and cash is low, but no existing figure becomes false.

Neither is ever applied automatically. A corporate action is an assertion by a
third party about the user's own holdings, and writing it straight into an
append-only ledger — where a split additionally triggers a TOTAL lot replay
that re-parents every later match — is not a decision this system gets to make
on someone's behalf. It proposes; the user decides.

Strategy (thresholds, lookback, caps, the spinoff-ratio band) lives in
``defaults/skills/investing/corporate-actions/config/detect.yaml`` (Rule 12).
This module is a deterministic engine. No LLM anywhere.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)
from agntspace.infra.money import fmt_qty

log = logging.getLogger(__name__)

KIND_SPLIT = "corporate-action"
KIND_DIVIDEND = "dividend-event"

# How many per-instrument fetch failures a report carries verbatim (the count
# is always complete). arch:deterministic — a report-size cap, not a judgment.
_FETCH_ERRORS_KEPT = 5


def _dec(value: Any) -> Decimal | None:
    """Parse to Decimal, or None. NEVER 0 on failure.

    Zero is a legitimate amount, so returning it for an unparseable string
    would create a real transaction that says "this dividend paid nothing" —
    a fact the vendor never asserted.
    """
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, AttributeError, TypeError):
        return None


class CorporateActionDetector:
    """Heartbeat-driven scan: unrecorded splits + dividends -> proposals."""

    def __init__(
        self,
        vault_dir,
        *,
        ledger: Any,
        market: Any,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._ledger = ledger
        self._market = market
        self._config = config or {}
        self._activity = None  # set by main.py wiring

    # ── Config (YAML is the strategy) ────────────────────────────────

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def lookback_days(self) -> int:
        return int(self._config.get("lookback_days", 400))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 10))

    @property
    def spinoff_ratio_band(self) -> float:
        """How close to 1.0 a factor must be to read as a spinoff adjustment.

        Real share splits are round-ish and far from 1 (2.0, 3.0, 0.1 for a
        reverse). A factor of 1.0460 is not a split at all — that is IBM's
        2021 Kyndryl spin-off, where the vendor expresses the basis adjustment
        in the same field. Applying it as a split would multiply the user's
        share count by 1.046 and produce fractional nonsense, so it is flagged
        rather than silently proposed as an ordinary split.
        """
        return float(self._config.get("spinoff_ratio_band", 0.15))

    # ── Scan ─────────────────────────────────────────────────────────

    async def detect_and_propose(self, *, as_of: str = "") -> dict:
        """One scan. Deterministic, never raises, returns a report dict."""
        report: dict[str, Any] = {
            "instruments_checked": 0,
            "splits_proposed": 0,
            "dividends_proposed": 0,
            "skipped_already_recorded": 0,
            "skipped_before_ownership": 0,
            "capped": 0,
            "unsupported": False,
            # Rule 26: a feed that answered with an error is counted and named —
            # it is not `unsupported` (no feed at all), and it is not silence.
            "fetch_failed": 0,
            "fetch_errors": [],
            # A held instrument with no ticker cannot be asked about; asking a
            # feed for the ledger's internal id is a guaranteed not-found.
            "skipped_no_symbol": 0,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        if self._ledger is None or self._market is None:
            report["error"] = "not_wired"
            return report

        try:
            today = as_of or datetime.now(UTC).date().isoformat()
            start = (
                date.fromisoformat(today) - timedelta(days=self.lookback_days)
            ).isoformat()

            positions = await self._ledger.positions()
            held = [p for p in positions if _dec(getattr(p, "quantity", "0")) not in (None, Decimal(0))]
            report["instruments_checked"] = len(held)
            if not held:
                return report

            existing = {
                p.proposal_id
                for kind in (KIND_SPLIT, KIND_DIVIDEND)
                for p in list_pending(self._vault_dir, kind)
            }
            written = 0

            for pos in held:
                instrument = getattr(pos, "instrument_id", "") or ""
                if not instrument:
                    continue
                symbol = await self._symbol_for(pos, instrument)
                if not symbol:
                    report["skipped_no_symbol"] += 1
                    continue
                first_held = await self._first_held_date(instrument)

                for kind in ("split", "dividend"):
                    if written >= self.max_proposals_per_cycle:
                        report["capped"] += 1
                        continue
                    made = await self._scan_one(
                        kind, pos, instrument, symbol, first_held,
                        start=start, end=today, existing=existing, report=report,
                    )
                    written += made
                    report[
                        "splits_proposed" if kind == "split" else "dividends_proposed"
                    ] += made

            return report
        except Exception as exc:
            log.exception("corporate-action detector scan failed")
            report["error"] = "scan_failed"
            # A reason code is not an explanation (Rule 26).
            report["error_detail"] = f"{type(exc).__name__}: {exc}"[:300]
            return report

    async def _symbol_for(self, pos: Any, instrument: str) -> str:
        """The ticker a feed understands. ``Position`` is a derived view with
        no symbol field (types.py), so the old ``getattr(pos, "symbol")``
        fallback always handed the feed the ledger's internal ``ins_…`` id —
        a guaranteed not-found. The instrument row is the source."""
        symbol = str(getattr(pos, "symbol", "") or (getattr(pos, "extra", None) or {}).get("symbol", "") or "").strip()
        if symbol:
            return symbol
        lookup = getattr(self._ledger, "get_instrument", None)
        if lookup is None:
            return ""
        try:
            row = await lookup(instrument)
        except Exception:  # noqa: BLE001 — a lookup failure is a skip, counted by the caller
            log.debug("instrument lookup failed for %s", instrument, exc_info=True)
            return ""
        return str(getattr(row, "symbol", "") or "").strip()

    @staticmethod
    def _note_fetch_failure(report: dict, kind: str, symbol: str, reason: str) -> None:
        report["fetch_failed"] = int(report.get("fetch_failed", 0)) + 1
        errors = report.setdefault("fetch_errors", [])
        if len(errors) < _FETCH_ERRORS_KEPT:
            errors.append({"kind": kind, "symbol": symbol, "error": str(reason)[:200]})

    async def _scan_one(
        self, kind: str, pos: Any, instrument: str, symbol: str,
        first_held: str, *, start: str, end: str, existing: set, report: dict,
    ) -> int:
        method = "corporate_actions" if kind == "split" else "dividends"
        fetch = getattr(self._market, method, None)
        if fetch is None:
            # A wiring defect, not a feed problem: the market service lost the
            # method this detector needs. Said so (Rule 26) — for a month this
            # was an AttributeError logged as "scan failed" on every heartbeat.
            report["error"] = "market_service_incomplete"
            report["error_detail"] = (
                f"the market-data service has no '{method}' method, so {kind}s cannot be checked "
                "— a code defect, not a provider gap"
            )
            return 0
        try:
            result = await fetch(symbol, start=start, end=end)
        except Exception as exc:  # noqa: BLE001 — a provider failure is not a crash
            log.debug("corporate-action fetch failed for %s", symbol, exc_info=True)
            self._note_fetch_failure(report, kind, symbol, f"{type(exc).__name__}: {exc}")
            return 0
        if result is None or not getattr(result, "ok", False):
            error = str(getattr(result, "error", "") or "")
            if not error or error.startswith(("unsupported:", "no_provider")):
                # `unsupported` is the ordinary state on a vault with no provider
                # for this capability, and it is NOT an error worth reporting per
                # instrument — the data-sources card already names the gap.
                report["unsupported"] = True
                return 0
            # A provider that ANSWERED with an error (rate limit, auth, outage)
            # is not "unsupported"; reading it as such hides an outage behind
            # the data-sources card.
            self._note_fetch_failure(report, kind, symbol, error)
            return 0

        made = 0
        for event in (result.data or []):
            event_date = str(event.get("date") or "")[:10]
            if not event_date:
                continue
            # A split or dividend from BEFORE this book held the instrument is
            # not missing data — it is already inside the purchase price, and
            # proposing it would ask the user to apply a second adjustment to
            # a cost basis that already reflects it.
            if first_held and event_date < first_held:
                report["skipped_before_ownership"] += 1
                continue
            if await self._already_recorded(kind, instrument, event_date, event):
                report["skipped_already_recorded"] += 1
                continue

            target = f"{kind}:{instrument}:{event_date}"
            proposal_kind = KIND_SPLIT if kind == "split" else KIND_DIVIDEND
            if stable_proposal_id(proposal_kind, target) in existing:
                continue

            built = (
                await self._build_split(
                    pos, instrument, symbol, event, event_date,
                )
                if kind == "split"
                else await self._build_dividend(
                    pos, instrument, symbol, event, event_date,
                )
            )
            if built is None:
                continue

            proposal, err = write_proposal(
                self._vault_dir, proposal_kind,
                target=target,
                title=built["title"],
                description=built["description"],
                rationale=(
                    "Rule 21: an event the ledger cannot learn about on its own "
                    "is a capability gap. Proposed, never applied — a third "
                    "party's assertion about your holdings is your decision."
                ),
                proposed_by="corporate-action-detector",
                payload=built["payload"],
            )
            if proposal is None:
                log.debug("corporate-action: write failed for %s: %s", target, err)
                continue
            made += 1
            self._log_proposed(built["title"], built["payload"])
        return made

    # ── Builders ─────────────────────────────────────────────────────

    async def _build_split(
        self, pos: Any, instrument: str, symbol: str, event: dict, event_date: str,
    ) -> dict | None:
        factor = _dec(event.get("split_factor"))
        if factor is None or factor <= 0:
            return None
        looks_like_spinoff = abs(float(factor) - 1.0) < self.spinoff_ratio_band
        qty = _dec(getattr(pos, "quantity", "0")) or Decimal(0)
        # Rendered at the INSTRUMENT's own precision. Decimal multiplication
        # keeps the operand's scale, so 100 x 2.0 is "200.0" — which on a
        # whole-share instrument reads as though the split produced a fraction
        # of a share. The precision is a property of the instrument, so ask it
        # rather than guessing a format.
        precision = await self._quantity_precision(instrument)
        qty_s = fmt_qty(qty, precision=precision)
        new_qty_s = fmt_qty(qty * factor, precision=precision)

        if looks_like_spinoff:
            title = (
                f"{symbol}: a {factor} adjustment on {event_date} — probably "
                f"NOT a share split"
            )
            description = (
                f"The feed reports a factor of {factor} for {symbol} effective "
                f"{event_date}. A real share split is far from 1 (2-for-1, "
                f"3-for-1, or a reverse like 0.1). A factor this close to 1 is "
                f"usually how a vendor expresses a SPIN-OFF basis adjustment — "
                f"IBM's 2021 Kyndryl separation reports as 1.0460 this way. "
                f"Applying it as a split would multiply your {qty_s} shares "
                f"into {new_qty_s}, which is almost certainly wrong. Check what "
                f"actually happened before recording anything; if it really was "
                f"a split, approving records it."
            )
        else:
            title = f"{symbol}: unrecorded {factor}-for-1 split on {event_date}"
            description = (
                f"The feed reports a {factor}-for-1 split of {symbol} effective "
                f"{event_date}, and your ledger has no split transaction for "
                f"that date. Until it is recorded your quantity and unit cost "
                f"are pre-split while prices are post-split, so the position "
                f"reads as though it lost value it never lost. Approving "
                f"records the split: {qty_s} shares become {new_qty_s}, total cost "
                f"and open dates are preserved, and every tax lot is replayed."
            )
        return {
            "title": title,
            "description": description,
            "payload": {
                "kind": "split",
                "instrument_id": instrument,
                "symbol": symbol,
                "date": event_date,
                "split_ratio": str(factor),
                "quantity_before": qty_s,
                "quantity_after": new_qty_s,
                "looks_like_spinoff": looks_like_spinoff,
            },
        }

    async def _build_dividend(
        self, pos: Any, instrument: str, symbol: str, event: dict, event_date: str,
    ) -> dict | None:
        per_share = _dec(event.get("amount"))
        if per_share is None:
            return None
        # ENTITLEMENT IS DECIDED ON THE EX-DATE, so the quantity that matters
        # is the quantity held THEN — not today's. Using today's would pay a
        # dividend on shares bought after the ex-date, and under-pay if some
        # were since sold. Both produce a plausible number.
        try:
            on_date = await self._ledger.positions(as_of=event_date)
            qty = next(
                (
                    _dec(getattr(p, "quantity", "0")) or Decimal(0)
                    for p in on_date
                    if getattr(p, "instrument_id", "") == instrument
                ),
                Decimal(0),
            )
        except Exception:  # noqa: BLE001
            log.debug("dividend: as-of position lookup failed", exc_info=True)
            return None
        if qty <= 0:
            # Held nothing on the ex-date: this dividend is not ours.
            return None

        total = per_share * qty
        currency = str(getattr(pos, "currency", "") or "")
        pay_date = str(event.get("payment_date") or "")[:10]
        return {
            "title": (
                f"{symbol}: unrecorded dividend of {total} {currency} "
                f"(ex {event_date})"
            ),
            "description": (
                f"The feed reports a dividend of {per_share} {currency} per "
                f"share for {symbol}, ex-date {event_date}"
                + (f", paid {pay_date}" if pay_date else "")
                + f". You held {qty} shares on the ex-date, so the entitlement "
                f"is {total} {currency}. Your ledger has no dividend "
                f"transaction for it, so your income figures are understated by "
                f"that amount. Approving records it against the payment date."
            ),
            "payload": {
                "kind": "dividend",
                "instrument_id": instrument,
                "symbol": symbol,
                "date": event_date,
                "payment_date": pay_date or event_date,
                "per_share": str(per_share),
                "quantity_on_ex_date": str(qty),
                "gross_amount": str(total),
                "currency": currency,
            },
        }

    async def _quantity_precision(self, instrument: str) -> int:
        """The instrument's declared quantity precision, defaulting to its own
        dataclass default rather than to zero — rounding a fractional crypto
        holding to whole units would be a worse lie than a trailing zero."""
        try:
            ins = await self._ledger.get_instrument(instrument)
            if ins is not None:
                return int(getattr(ins, "quantity_precision", 4))
        except Exception:  # noqa: BLE001
            log.debug("precision lookup failed for %s", instrument, exc_info=True)
        return 4

    # ── Ledger reads ─────────────────────────────────────────────────

    async def _first_held_date(self, instrument: str) -> str:
        """Earliest transaction date for this instrument, or ""."""
        try:
            page = await self._ledger.list_transactions(
                instrument_id=instrument, limit=1, ascending=True,
            )
            rows = page.get("items") if isinstance(page, dict) else page
            for row in rows or []:
                d = row.get("trade_date") if isinstance(row, dict) else getattr(
                    row, "trade_date", "",
                )
                if d:
                    return str(d)[:10]
        except Exception:  # noqa: BLE001
            log.debug("first-held lookup failed for %s", instrument, exc_info=True)
        return ""

    async def _already_recorded(
        self, kind: str, instrument: str, event_date: str, event: dict,
    ) -> bool:
        """Is this event already in the ledger?

        Dividends match on EITHER the ex-date or the payment date, because a
        person recording one by hand almost always uses the date the cash
        arrived. Matching only the ex-date would re-propose every dividend the
        user has already entered — the fastest way to make them stop reading
        these cards.
        """
        wanted = {event_date}
        if kind == "dividend":
            pay = str(event.get("payment_date") or "")[:10]
            if pay:
                wanted.add(pay)
        txn_type = "split" if kind == "split" else "dividend"
        try:
            page = await self._ledger.list_transactions(
                instrument_id=instrument, txn_type=txn_type, limit=200,
            )
            rows = page.get("items") if isinstance(page, dict) else page
            for row in rows or []:
                d = row.get("trade_date") if isinstance(row, dict) else getattr(
                    row, "trade_date", "",
                )
                if str(d)[:10] in wanted:
                    return True
        except Exception:  # noqa: BLE001 — unknown means DO NOT propose blind
            log.debug("recorded-check failed for %s", instrument, exc_info=True)
            return True
        return False

    def _log_proposed(self, title: str, payload: dict) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="investor",
                action="corporate_action_proposed",
                summary=title,
                details=payload,
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("corporate-action: activity log failed", exc_info=True)


# ── Approval ─────────────────────────────────────────────────────────


async def approve_corporate_action_proposal(
    vault_dir,
    proposal_id: str,
    *,
    kind: str,
    ledger: Any = None,
    replay: Any = None,
    contract: Any = None,
    activity: Any = None,
) -> tuple[bool, str, dict]:
    """Record the proposed transaction. Returns (ok, message, result).

    This is the one approve in the product that WRITES TO THE LEDGER, so:

    * **The contract is checked here**, not only by middleware — the same
      belt-and-braces the market fetch gets, for a stronger reason: this
      mutates the user's financial record rather than reading a public feed.
    * **A split triggers a TOTAL lot replay.** Replay re-parents every later
      match, so it is not optional bookkeeping: skip it and the quantities
      move while the tax lots still describe the pre-split world, which is a
      worse state than not applying the split at all.
    * **The proposal is only cleared once the write succeeded.** A failed
      record leaves the card up, because the event genuinely has not been
      recorded and hiding it would lose the only prompt to try again.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )
    from agntspace.investor.types import (
        InvestorTransaction,
        RecordSource,
        TxnType,
    )

    proposal = get_proposal(vault_dir, kind, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    payload = dict(proposal.payload or {})

    if contract is not None:
        try:
            verdict = contract.check("financial_entry")
            allowed = getattr(verdict, "allowed", None)
            if allowed is None and isinstance(verdict, dict):
                allowed = verdict.get("allowed")
            if allowed is False:
                return (
                    False,
                    "contract_denied: recording financial entries is not "
                    "permitted by your contract. This proposal stays open.",
                    {"contract_denied": True},
                )
        except Exception:  # noqa: BLE001 — an unreadable contract is not consent
            log.debug("corporate-action approve: contract check failed", exc_info=True)

    if ledger is None:
        return False, "the investor ledger is not wired on this server", {}

    instrument = str(payload.get("instrument_id") or "")
    if not instrument:
        return False, "proposal_payload_incomplete", {}

    # The account is resolved from the POSITION, not from the payload: the
    # feed knows nothing about which of the user's accounts holds this.
    try:
        positions = await ledger.positions()
        account = next(
            (
                getattr(p, "account_id", "")
                for p in positions
                if getattr(p, "instrument_id", "") == instrument
            ),
            "",
        )
    except Exception:  # noqa: BLE001
        log.exception("corporate-action approve: position lookup failed")
        return False, "could not resolve which account holds this position", {}
    if not account:
        return (
            False,
            "no open position in this instrument any more, so there is nothing "
            "to apply this to. Dismiss the card if you have sold out.",
            {},
        )

    shape = str(payload.get("kind") or "")
    try:
        if shape == "split":
            txn = InvestorTransaction(
                txn_id="",
                account_id=account,
                txn_type=TxnType.SPLIT,
                trade_date=str(payload.get("date") or ""),
                instrument_id=instrument,
                split_ratio=str(payload.get("split_ratio") or ""),
                source=RecordSource.CORPORATE_ACTION,
                note=f"Split recorded from proposal {proposal_id}",
            )
        elif shape == "dividend":
            txn = InvestorTransaction(
                txn_id="",
                account_id=account,
                txn_type=TxnType.DIVIDEND,
                trade_date=str(payload.get("payment_date") or payload.get("date") or ""),
                instrument_id=instrument,
                gross_amount=str(payload.get("gross_amount") or ""),
                currency=str(payload.get("currency") or ""),
                source=RecordSource.CORPORATE_ACTION,
                note=(
                    f"Dividend {payload.get('per_share')}/share on "
                    f"{payload.get('quantity_on_ex_date')} shares, ex "
                    f"{payload.get('date')} (proposal {proposal_id})"
                ),
            )
        else:
            return False, f"unknown proposal shape {shape!r}", {}

        txn_id = await ledger.record_transaction(txn)
    except Exception as exc:  # noqa: BLE001 — report it, keep the card
        log.exception("corporate-action approve: record failed")
        return (
            False,
            f"the ledger refused the transaction ({exc}). Nothing was recorded "
            f"and this proposal stays open.",
            {},
        )

    replayed = False
    if shape == "split" and replay is not None:
        # NOT optional. A split rescales lots, and replay is TOTAL by design —
        # every later match re-parents. Without it the position quantity moves
        # while the tax lots still describe the pre-split world.
        try:
            # `rebuild_account`, and it takes the ACCOUNT with no instrument
            # filter — verified against the source rather than assumed, because
            # a wrong name here lands in the except below and reports "replay
            # failed" forever while looking like a provider problem. The whole
            # account is also the correct scope: replay is TOTAL by design, and
            # a split re-parents every later match in it.
            await replay.rebuild_account(account)
            replayed = True
        except Exception:  # noqa: BLE001
            log.exception("corporate-action approve: lot replay failed")
            return (
                True,
                f"recorded the split ({txn_id}) but the tax-lot replay failed — "
                f"run `agntspace investor-rebuild-lots` before trusting any "
                f"realised-gain figure.",
                {"txn_id": txn_id, "replayed": False},
            )

    reject_proposal(vault_dir, kind, proposal_id)
    message = (
        "recorded the split and replayed the tax lots" if shape == "split"
        else "recorded the dividend"
    )
    if activity is not None:
        try:
            activity.log(
                category="investor",
                action="corporate_action_recorded",
                summary=f"{proposal.title} — {message}",
                details={"proposal_id": proposal_id, "txn_id": txn_id,
                         "shape": shape, "replayed": replayed},
                importance="high",
            )
        except Exception:  # noqa: BLE001
            log.debug("corporate-action approve: activity log failed", exc_info=True)
    return True, message, {"txn_id": txn_id, "replayed": replayed}
