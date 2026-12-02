"""The production caller for the provider layer — fetch, then WRITE a mark.

Phase 1 valued the book from numbers a human typed. This is the seam where a
number starts arriving from somewhere the user cannot see, so every property
built in Phase 1 has to survive the transition intact:

**A fetched datum is stored under the PROVIDER's own date, never today's.** The
ECB publishes on TARGET business days; a Saturday fetch returns Friday's rate,
and storing it as Saturday's would invent a rate that never existed. The stored
``as_of``/``rate_date`` comes from ``Provenance.as_of``, which the type already
refused to let a provider default to the clock.

**A fetched datum is stored under the PROVIDER's name as its source**, not
"auto" or "market". `PriceStore`/`FxStore` both key on source, so a provider
close and a manual mark for the same day coexist and the user can see which one
a valuation used, and override it by hand at any time.

**Nothing here synthesises.** A pair nobody can answer is a *reported failure*,
not a gap quietly filled with the last known value. The valuation engine
already excludes an unpriced position and counts it, which is strictly better
than a number nobody can source.

**Every count in the report is a real count** (Rule 20). A run stopped by the
configured ceiling reports how many it did not reach; a run that skipped data
it already held says so separately from one that fetched nothing. "Refreshed 0"
and "refreshed 0 of 40, capped at 25" are different facts and the caller must
be able to tell them apart.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from agntspace.infra.money import MoneyError
from agntspace.infra.pii_redaction import redact
from agntspace.integrations.market.base import Capability, MarketResult, PricePoint, err
from agntspace.integrations.market.symbols import match_listings

if TYPE_CHECKING:
    from collections.abc import Sequence

    from agntspace.infra.fx import FxStore
    from agntspace.integrations.market.config import MarketConfig
    from agntspace.integrations.market.registry import MarketDataRegistry
    from agntspace.investor.ledger import InvestorLedger
    from agntspace.investor.prices import PriceStore

log = logging.getLogger(__name__)

__all__ = ["MarketDataService", "RefreshReport"]


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


@dataclass
class RefreshReport:
    """What one refresh run actually did. Every number is measured.

    ``capped_out`` exists so a truncated run can never read as a complete one:
    a ceiling that silently drops work is the silent-cap bug class one level up
    from the counts Rule 20 governs.
    """

    kind: str
    requested: int = 0
    written: int = 0
    skipped_present: int = 0
    capped_out: int = 0
    failures: list[dict] = None  # type: ignore[assignment]
    stale: list[dict] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.failures is None:
            self.failures = []
        if self.stale is None:
            self.stale = []

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "requested": self.requested,
            "written": self.written,
            "skipped_present": self.skipped_present,
            "capped_out": self.capped_out,
            "capped": self.capped_out > 0,
            "failed": len(self.failures),
            "failures": self.failures,
            "stale": self.stale,
        }


class MarketDataService:
    """Fetch through the registry; write through the investor stores."""

    def __init__(
        self,
        registry: MarketDataRegistry,
        config: MarketConfig,
        *,
        prices: PriceStore | None = None,
        fx: FxStore | None = None,
        ledger: InvestorLedger | None = None,
        credential_lookup: Any = None,
        valuation_engine: Any = None,
    ) -> None:
        self._registry = registry
        self._config = config
        self._prices = prices
        self._fx = fx
        self._ledger = ledger
        # Read at pair-derivation time for `declared_base_currency` — the
        # roll-up base from valuation.yaml. Held by reference so a policy
        # change needs no service rebuild.
        self._valuation_engine = valuation_engine
        # Used ONLY to answer "is a key stored for this provider" — the value
        # is never returned, logged or rendered. A settings page needs to show
        # connected-or-not; it never needs the secret back, and a surface that
        # can echo a key is a surface that will eventually echo it somewhere.
        self._credential_lookup = credential_lookup

    @property
    def registry(self) -> MarketDataRegistry:
        return self._registry

    @property
    def config(self) -> MarketConfig:
        return self._config

    @property
    def configured(self) -> bool:
        return bool(self._registry.providers)

    # ── what is connected ────────────────────────────────────────────────

    async def data_sources(self, *, probe: bool = False) -> dict:
        """The health card's payload.

        ``probe`` costs a liveness call per provider, so it is opt-in: the card
        renders the configuration for free and only reaches the network when
        the user asks it to.

        # arch:bounded-by-domain — bounded by the capability enum and the
        # user's own configured providers; there is no limit to page past.
        """
        matrix = self._registry.capability_matrix()
        providers = [
            {
                "name": name,
                "capabilities": sorted(c.value for c in provider.capabilities),
            }
            for name, provider in sorted(self._registry.providers.items())
        ]
        # A capability with an empty chain is a GAP the user can act on, so it
        # is named rather than merely absent from the matrix.
        gaps = sorted(cap for cap, names in matrix.items() if not names)

        out: dict[str, Any] = {
            "configured": self.configured,
            "providers": providers,
            "provider_count": len(providers),
            # Every DECLARED provider, including the ones switched off. The
            # card needs both: `providers` is what is answering questions now,
            # `catalog` is what the user can act on.
            "catalog": self.catalog(),
            "capability_matrix": matrix,
            "gaps": gaps,
            "warnings": list(self._config.warnings),
            "limits": {
                "max_instruments_per_run": self._config.max_instruments_per_run,
                "max_pairs_per_run": self._config.max_pairs_per_run,
                "skip_if_present": self._config.skip_if_present,
                "stale_after_days": self._config.stale_after_days,
            },
            # `scheduled` is the honest answer to "is this running on its own":
            # `auto` alone is not, because a cadence-less schedule cannot be
            # registered and would leave the card claiming a timer that does
            # not exist.
            "schedule": {
                "auto": self._config.auto_refresh,
                "cadence": self._config.schedule,
                "scheduled": self._config.scheduled,
            },
        }
        if probe:
            out["health"] = await self._registry.health()
        return out

    def _has_credential(self, name: str) -> bool:
        """Whether a secret is stored under this name. Never returns it."""
        if not name:
            return False
        lookup = self._credential_lookup
        if lookup is None:
            from agntspace.integrations.market.config import (  # noqa: PLC0415
                default_credential_lookup,
            )

            lookup = default_credential_lookup
        try:
            return bool(lookup(name))
        except Exception:  # noqa: BLE001 — an unreadable store is "not stored"
            log.debug("credential probe failed for %r", name, exc_info=True)
            return False

    def catalog(self) -> list[dict]:
        """Every DECLARED provider and what it needs to work.

        The settings surface reads this. It includes providers that are
        switched off, because those are exactly the ones a user came to the
        page to turn on — and each row says what is missing, so "why can I not
        enable this" is answered on the card rather than in a support thread.

        # arch:bounded-by-domain — one row per provider the user declared;
        # there is no limit to page past.
        """
        rows: list[dict] = []
        for spec in self._config.providers:
            credential = spec.credential_name
            has_credential = self._has_credential(credential)
            rows.append({
                "name": spec.name,
                "kind": spec.builtin,
                "enabled": spec.enabled,
                "capabilities": list(spec.declared_capabilities),
                "credential_name": credential,
                "needs_credential": bool(credential),
                "has_credential": has_credential,
                # The one thing the UI must not have to work out for itself.
                "ready": (not credential) or has_credential,
                "live": spec.name in self._registry.providers,
            })
        return sorted(rows, key=lambda r: r["name"])

    # ── what the book needs ──────────────────────────────────────────────

    async def portfolio_pairs(self) -> list[tuple[str, str]]:
        """Currency pairs the live book actually needs, oldest holding first.

        Derived from the positions themselves rather than from a configured
        watch list: a pair matters exactly when something is held in one
        currency inside an account reported in another — OR when any held /
        cash currency must reach the DECLARED roll-up base (valuation.yaml
        `base_currency`). The declared leg is what the per-account view
        cannot see: a USD instrument inside a USD account needs no
        conversion for its own account, but the SEK portfolio total needs
        USD/SEK — measured live 2026-08-25 as `fx: 0/0 stored` while the
        roll-up refused on a 22-day-old rate.
        """
        if self._ledger is None:
            return []
        accounts = {a.account_id: a for a in await self._ledger.list_accounts()}
        pairs: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()

        def _add(pair: tuple[str, str]) -> None:
            if all(pair) and pair[0] != pair[1] and pair not in seen:
                seen.add(pair)
                pairs.append(pair)

        currencies: set[str] = set()
        for position in await self._ledger.positions():
            account = accounts.get(position.account_id)
            base_ccy = ((account.base_currency if account else "") or "").upper()
            held_ccy = (position.currency or "").upper()
            currencies.add(held_ccy)
            if base_ccy and held_ccy:
                _add((held_ccy, base_ccy))
        declared = str(
            getattr(self._valuation_engine, "declared_base_currency", "") or ""
        ).upper()
        if declared:
            # Cash converts too: every account's own base must reach the
            # declared base or TWR/MWR refuse on unconvertible cash.
            for account in accounts.values():
                currencies.add(
                    ((account.base_currency or "") if account else "").upper()
                )
            for ccy in sorted(c for c in currencies if c):
                _add((ccy, declared))
        return pairs

    async def portfolio_instruments(self) -> list[str]:
        """Instrument ids with a live (non-zero) position."""
        if self._ledger is None:
            return []
        out: list[str] = []
        seen: set[str] = set()
        for position in await self._ledger.positions():
            inst = position.instrument_id
            if inst and inst not in seen:
                seen.add(inst)
                out.append(inst)
        return out

    # ── refresh ──────────────────────────────────────────────────────────

    def _apply_cap(self, items: Sequence[Any], cap: int) -> tuple[list[Any], int]:
        """Trim to the configured ceiling and return what was left behind."""
        if cap <= 0 or len(items) <= cap:
            return list(items), 0
        return list(items[:cap]), len(items) - cap

    def _staleness(self, as_of: str) -> int:
        try:
            published = date.fromisoformat(as_of[:10])
        except (ValueError, TypeError):
            return 0
        return max(0, (datetime.now(UTC).date() - published).days)

    async def refresh_fx(
        self, pairs: Sequence[tuple[str, str]] | None = None
    ) -> RefreshReport:
        """Fetch and store one rate per pair. Failures are named, never hidden."""
        report = RefreshReport(kind="fx")
        if self._fx is None:
            report.failures.append(
                {"pair": "", "error": "no_store: the FX store is not wired"}
            )
            return report

        wanted = list(pairs) if pairs is not None else await self.portfolio_pairs()
        wanted, report.capped_out = self._apply_cap(
            wanted, self._config.max_pairs_per_run
        )
        report.requested = len(wanted)

        today = _today()
        for base, quote in wanted:
            label = f"{base}/{quote}"
            if self._config.skip_if_present:
                # Note `try_get_rate` resolves through the full ladder, so an
                # inverted or triangulated same-day rate also counts as held.
                # That is intended: the question this asks is "do we already
                # have a usable answer for today", not "is there a direct row",
                # and spending a fetch to duplicate an answer we can already
                # give is exactly what the quota ceiling exists to avoid.
                held = await self._fx.try_get_rate(
                    base=base, quote=quote, as_of=today, max_staleness_days=0
                )
                if held is not None:
                    report.skipped_present += 1
                    continue

            result = await self._registry.fetch(
                Capability.FX_RATE, "fx_rate", base, quote
            )
            if not result.ok or result.provenance is None:
                report.failures.append({"pair": label, "error": result.error})
                continue

            data = result.data or {}
            try:
                await self._fx.put_rate(
                    base=base,
                    quote=quote,
                    # The PROVIDER's publication date, never today's.
                    rate_date=result.provenance.as_of,
                    rate=str(data.get("rate", "")),
                    source=result.provenance.provider,
                    as_of=result.provenance.as_of,
                )
            except MoneyError as exc:
                # A rate that will not store is a failure, not a silent skip —
                # a zero or inverted rate is exactly what this must not swallow.
                report.failures.append({"pair": label, "error": f"rejected: {exc}"})
                continue

            report.written += 1
            age = self._staleness(result.provenance.as_of)
            if self._config.stale_after_days and age > self._config.stale_after_days:
                report.stale.append(
                    {"pair": label, "as_of": result.provenance.as_of, "days": age}
                )
        return report

    async def _listing_identity(self, instrument_id: str) -> tuple[str, str] | None:
        """``(symbol, currency)`` to ask a feed, or None when there is no ticker.

        With no ledger the caller already passed a symbol (the unit-test and
        the explicit-id path). A ledger row is the book's instrument: its
        ``symbol`` is what a feed understands, and the internal id is not.
        """
        lookup = getattr(self._ledger, "get_instrument", None)
        if lookup is None:
            return instrument_id, ""
        try:
            inst = await lookup(instrument_id)
        except Exception:  # noqa: BLE001 — a lookup failure is reported, not guessed
            log.warning(
                "market refresh: instrument lookup failed for %s",
                instrument_id, exc_info=True,
            )
            return instrument_id, ""
        if inst is None:
            return instrument_id, ""
        symbol = str(getattr(inst, "symbol", "") or "").strip()
        currency = str(getattr(inst, "currency", "") or "").strip()
        if not symbol:
            return None
        return symbol, currency

    async def _alias_symbol(self, instrument_id: str, source: str) -> str:
        """The newest symbol this provider has already been matched to."""
        lookup = getattr(self._ledger, "aliases_for", None)
        if lookup is None:
            return ""
        try:
            rows = await lookup(instrument_id)
        except Exception:  # noqa: BLE001
            log.warning(
                "market refresh: alias lookup failed for %s",
                instrument_id, exc_info=True,
            )
            return ""
        chosen = ""
        stamp = ""
        for row in rows or ():
            if str(getattr(row, "source", "") or "") != source:
                continue
            alias = str(getattr(row, "alias", "") or "").strip()
            created = str(getattr(row, "created_at", "") or "")
            if alias and created >= stamp:
                stamp = created
                chosen = alias
        return chosen

    async def _remember_alias(
        self, instrument_id: str, source: str, symbol: str,
    ) -> None:
        from agntspace.investor.types import InstrumentAlias

        add = getattr(self._ledger, "add_alias", None)
        if add is None or not symbol:
            return
        try:
            await add(InstrumentAlias(
                instrument_id=instrument_id,
                alias=symbol,
                source=source,
                confidence="matched",
            ))
        except Exception:  # noqa: BLE001 — the price still stored; the next fetch can search again
            log.warning(
                "market refresh: could not store provider symbol %s for %s",
                symbol, instrument_id, exc_info=True,
            )

    @staticmethod
    def _has_points(result: MarketResult[Any]) -> bool:
        return bool(result.ok and result.data)

    @staticmethod
    def _symbol_miss(result: MarketResult[Any]) -> bool:
        """The symbol was asked and the provider has no series for it.

        A quota error, a transport failure and an unsupported capability are
        not misses — searching on those would spend another call to paper
        over an outage.
        """
        if result.is_not_found:
            return True
        if result.ok and not result.data:
            return True
        error = result.error or ""
        return error == "empty_series" or error.startswith("no_dated_rows")

    @staticmethod
    def _plan_refusal(result: MarketResult[Any]) -> bool:
        """HTTP 402: this plan does not include the listing. Not a typo.

        Retrying the same provider with an exchange suffix spends another
        call on the same refusal. A later provider can still be asked for
        the listing a search named.
        """
        return (result.error or "").startswith("http: 402")

    async def _fetch_daily_close(
        self, instrument_id: str, symbol: str, currency: str,
    ) -> MarketResult[Any]:
        """Ask each close provider, then one unique exchange-suffixed listing.

        The registry's shared ``fetch`` sends one symbol down the whole chain
        and stops on ``not_found``. A Stockholm share is ``VOLV-B`` in the
        book and ``VOLV-B.ST`` at the feed, and the book's id is neither, so
        this walk resolves per provider. Several listings that all qualify
        are a refusal, not a pick. A plan refusal (402) is not a miss: the
        listing search still runs, and the symbol it finds is what the next
        provider is asked. Every provider that failed stays in the error, so
        a later rate-limit does not hide the refusal that explained the gap.
        """
        names = self._registry.chain(Capability.DAILY_CLOSE)
        if not names:
            return err(
                "no_provider",
                "nothing is configured to answer daily_close. Connect a "
                "market-data provider, or record the value by hand — do NOT "
                "estimate it.",
            )
        last: MarketResult[Any] | None = None
        ambiguous: MarketResult[Any] | None = None
        resolved = ""
        reasons: list[str] = []
        asked = 0

        def _keep(name: str, result: MarketResult[Any]) -> None:
            text = redact(result.error or "")
            reasons.append(f"{name}: {text}" if text else name)

        for name in names:
            provider = self._registry.providers.get(name)
            if provider is None or not provider.supports(Capability.DAILY_CLOSE):
                continue
            asked += 1
            feed_symbol = (
                await self._alias_symbol(instrument_id, name) or resolved or symbol
            )
            try:
                result = await provider.daily_close(feed_symbol)
            except Exception as exc:  # noqa: BLE001 — the next provider may answer
                log.warning(
                    "market refresh: %s raised on daily_close", name, exc_info=True,
                )
                last = err("provider_raised", f"{name}: {exc}")
                _keep(name, last)
                continue
            if self._has_points(result):
                if feed_symbol.strip().upper() != symbol.strip().upper():
                    await self._remember_alias(instrument_id, name, feed_symbol)
                return result
            if (
                self._symbol_miss(result)
                and provider.supports(Capability.INSTRUMENT_SEARCH)
            ):
                choice = await self._search_listing(
                    provider, symbol, currency, exclude=feed_symbol,
                )
                if choice.symbol and choice.symbol.strip().upper() != feed_symbol.strip().upper():
                    try:
                        retry = await provider.daily_close(choice.symbol)
                    except Exception as exc:  # noqa: BLE001
                        log.warning(
                            "market refresh: %s raised on resolved symbol",
                            name, exc_info=True,
                        )
                        last = err("provider_raised", f"{name}: {exc}")
                        _keep(name, last)
                        continue
                    if self._has_points(retry):
                        await self._remember_alias(instrument_id, name, choice.symbol)
                        return retry
                    resolved = resolved or choice.symbol
                    last = retry
                    _keep(name, retry)
                    continue
                if len(choice.matches) > 1 and ambiguous is None:
                    listed = ", ".join(choice.matches)
                    ambiguous = err(
                        "ambiguous_symbol",
                        f"{symbol} matches {listed} on {name} — not fetched, "
                        "because picking one would value the wrong listing. "
                        "Record the price by hand.",
                    )
                    last = ambiguous
                    _keep(name, ambiguous)
                    continue
            if (
                self._plan_refusal(result)
                and provider.supports(Capability.INSTRUMENT_SEARCH)
                and not resolved
            ):
                choice = await self._search_listing(
                    provider, symbol, currency, exclude=feed_symbol,
                )
                if (
                    choice.symbol
                    and choice.symbol.strip().upper() != feed_symbol.strip().upper()
                ):
                    resolved = choice.symbol
            last = result
            _keep(name, result)
        if ambiguous is not None and (last is None or not self._has_points(last)):
            return ambiguous
        if len(reasons) > 1:
            return err("providers_declined", "; ".join(reasons))
        if last is not None:
            return last
        if asked == 0:
            return err(
                "no_provider",
                f"the chain for daily_close names {len(names)} provider(s), "
                "none of which supports it. Add one that does, or record the "
                "value by hand — do NOT estimate it.",
            )
        return err(
            "all_providers_declined",
            f"{asked} provider(s) were asked for daily_close and none could answer",
        )

    async def _search_listing(self, provider: Any, symbol: str, currency: str, *, exclude: str):
        try:
            found = await provider.instrument_search(symbol)
        except Exception:  # noqa: BLE001
            log.warning(
                "market refresh: %s search failed for %s",
                getattr(provider, "name", "?"), symbol, exc_info=True,
            )
            return match_listings(symbol, currency, ())
        if not found.ok:
            return match_listings(symbol, currency, ())
        return match_listings(
            symbol, currency, list(found.data or []), exclude=exclude,
        )

    def _latest_point(self, points: list[PricePoint]) -> PricePoint | None:
        """The newest close by the provider's own date, whatever the row order."""
        dated = [p for p in points if (p.price_date or "").strip()]
        if not dated:
            return points[-1] if points else None
        return max(dated, key=lambda p: p.price_date)

    async def refresh_prices(
        self, instrument_ids: Sequence[str] | None = None
    ) -> RefreshReport:
        """Fetch and store the latest close per instrument.

        The feed is asked for the instrument's ticker, never its internal id.
        A bare ticker that the feed only lists with an exchange suffix is
        resolved when exactly one listing matches the symbol and the currency.
        """
        report = RefreshReport(kind="prices")
        if self._prices is None:
            report.failures.append(
                {"instrument_id": "", "error": "no_store: the price store is not wired"}
            )
            return report

        wanted = (
            list(instrument_ids)
            if instrument_ids is not None
            else await self.portfolio_instruments()
        )
        wanted, report.capped_out = self._apply_cap(
            wanted, self._config.max_instruments_per_run
        )
        report.requested = len(wanted)

        today = _today()
        for instrument_id in wanted:
            if self._config.skip_if_present:
                held = await self._prices.try_get_price(
                    instrument_id=instrument_id, as_of=today, max_staleness_days=0
                )
                if held is not None:
                    report.skipped_present += 1
                    continue

            identity = await self._listing_identity(instrument_id)
            if identity is None:
                report.failures.append({
                    "instrument_id": instrument_id,
                    "error": (
                        "no_symbol: this instrument has no ticker, so a provider "
                        "cannot be asked. Record the price by hand."
                    ),
                })
                continue
            symbol, currency = identity
            result = await self._fetch_daily_close(instrument_id, symbol, currency)
            if not result.ok or result.provenance is None:
                report.failures.append(
                    {"instrument_id": instrument_id, "error": result.error}
                )
                continue

            points = list(result.data or [])
            latest = self._latest_point(points)
            if latest is None:
                # An empty series is NOT "the price is zero" and NOT
                # "not_found" — it is a provider that answered with nothing,
                # and it is reported as exactly that.
                report.failures.append(
                    {"instrument_id": instrument_id, "error": "empty_series"}
                )
                continue

            try:
                await self._prices.put_price(
                    instrument_id=instrument_id,
                    price_date=latest.price_date or result.provenance.as_of,
                    close=latest.close,
                    currency=latest.currency or currency,
                    source=result.provenance.provider,
                    kind="close",
                    as_of=result.provenance.as_of,
                    note=result.provenance.describe(),
                )
            except MoneyError as exc:
                report.failures.append(
                    {"instrument_id": instrument_id, "error": f"rejected: {exc}"}
                )
                continue

            report.written += 1
            age = self._staleness(latest.price_date or result.provenance.as_of)
            if self._config.stale_after_days and age > self._config.stale_after_days:
                report.stale.append(
                    {
                        "instrument_id": instrument_id,
                        "as_of": latest.price_date,
                        "days": age,
                    }
                )
        return report

    async def refresh(
        self,
        *,
        fx: bool = True,
        prices: bool = True,
        pairs: Sequence[tuple[str, str]] | None = None,
        instrument_ids: Sequence[str] | None = None,
    ) -> dict:
        """Both halves of a refresh, with the run's own honest summary."""
        if not self.configured:
            # Not an error state — it is the state every vault starts in — but
            # it must never look like a run that found nothing to do.
            return {
                "ran": False,
                "reason": (
                    "no market-data provider is configured. Connect one in the "
                    "market-data skill config, or record prices by hand — do "
                    "NOT estimate them."
                ),
                "fx": None,
                "prices": None,
            }

        fx_report = await self.refresh_fx(pairs) if fx else None
        price_report = await self.refresh_prices(instrument_ids) if prices else None
        return {
            "ran": True,
            "reason": "",
            "fx": fx_report.as_dict() if fx_report else None,
            "prices": price_report.as_dict() if price_report else None,
            "written": (fx_report.written if fx_report else 0)
            + (price_report.written if price_report else 0),
        }

    # ── single lookups ───────────────────────────────────────────────────

    async def fx_rate(self, base: str, quote: str, *, on: str = "") -> dict:
        """One rate, WITHOUT storing it. For the agent's read path.

        Returns the provenance alongside the number every time. A caller that
        wants only the digits has to step past a field that says where it came
        from, which is the cheapest available defence against a bare number
        being quoted onward.
        """
        base, quote = (base or "").upper(), (quote or "").upper()
        if base and base == quote:
            return {
                "ok": True,
                "rate": "1",
                "base": base,
                "quote": quote,
                "provenance": {"provider": "identity", "as_of": on or _today()},
            }
        result = await self._registry.fetch(
            Capability.FX_RATE, "fx_rate", base, quote, on=on
        )
        if not result.ok or result.provenance is None:
            return {"ok": False, "error": result.error, "base": base, "quote": quote}
        data = dict(result.data or {})
        return {
            "ok": True,
            "base": base,
            "quote": quote,
            "rate": str(data.get("rate", "")),
            "as_of": result.provenance.as_of,
            "provenance": {
                "provider": result.provenance.provider,
                "source": result.provenance.source,
                "as_of": result.provenance.as_of,
                "freshness": result.provenance.freshness.value,
                "note": result.provenance.note,
                "describe": result.provenance.describe(),
            },
            "derived_via": data.get("via", ""),
        }

    async def instrument_search(self, query: str) -> dict:
        """Resolve "AMD" to the listings that could be meant. Never stores.

        The read behind the confirm card. Its whole reason to exist is that a
        typed symbol is ambiguous — AMD is listed in several venues in several
        currencies — and picking silently would attach the user's ledger to a
        security they do not own. So this returns CANDIDATES, plural, and the
        choice stays with the person who knows which one they hold.

        An empty candidate list is a real answer (no such symbol) and is
        reported as `ok` with nothing in it, distinct from a provider failure.
        """
        query = (query or "").strip()
        if not query:
            return {"ok": False, "error": "empty_query", "query": query, "candidates": []}

        result = await self._registry.fetch(
            Capability.INSTRUMENT_SEARCH, "instrument_search", query
        )
        if not result.ok or result.provenance is None:
            return {
                "ok": False,
                "error": result.error,
                "query": query,
                "candidates": [],
            }
        candidates = [dict(c) for c in (result.data or [])]
        return {
            "ok": True,
            "query": query,
            "candidates": candidates,
            "total": len(candidates),
            "has_more": False,
            "provenance": {
                "provider": result.provenance.provider,
                "source": result.provenance.source,
                "note": result.provenance.note,
                "describe": result.provenance.describe(),
            },
        }

    async def fundamentals(self, symbol: str) -> dict:
        """The latest reported ratios for one symbol, WITH their report date.

        The date is not decoration. Every consumer — and above all the verdict
        engine, which tests these numbers against thresholds the user wrote —
        needs to state "measured X in the report dated Y", because a falsifier
        tripped by a figure from the wrong quarter is a false alarm the user
        cannot tell from a real one. The provider layer refuses an undated
        payload outright, so an `ok` result here always carries one.
        """
        symbol = (symbol or "").strip()
        if not symbol:
            return {"ok": False, "error": "empty_symbol", "symbol": symbol}

        result = await self._registry.fetch(
            Capability.FUNDAMENTALS, "fundamentals", symbol
        )
        if not result.ok or result.provenance is None:
            return {"ok": False, "error": result.error, "symbol": symbol}
        data = dict(result.data or {})
        return {
            "ok": True,
            "symbol": symbol,
            "as_of": str(data.get("as_of") or ""),
            "metrics": dict(data.get("metrics") or {}),
            "stale_by_hours": result.provenance.stale_by_hours,
            "provenance": {
                "provider": result.provenance.provider,
                "source": result.provenance.source,
                "as_of": result.provenance.as_of,
                "freshness": result.provenance.freshness.value,
                "describe": result.provenance.describe(),
            },
        }

    # ── Dated events: splits and dividends ──────────────────────────────
    # The corporate-action detector (investor/corporate_actions.py) calls these
    # two on every heartbeat scan. Until 2026-09-07 the service had NEITHER:
    # the provider layer answered `corporate_actions` / `dividends` and nothing
    # routed the question, so every scan died on an AttributeError while the
    # detector's tests — written against a fake that had both — stayed green.
    # The result is returned AS IS (not reshaped like `fundamentals`), because
    # the caller must tell `unsupported:` / `no_provider` — the ordinary state
    # of a vault with no feed — from a provider that answered with an error,
    # and only the raw MarketResult carries that distinction.

    async def corporate_actions(
        self, symbol: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[dict]]:
        """Splits (and the spin-off basis adjustments some vendors report in
        the same field) for one symbol between two ISO dates."""
        symbol = (symbol or "").strip()
        if not symbol:
            return MarketResult(error="empty_symbol")
        return await self._registry.fetch(
            Capability.CORPORATE_ACTIONS, "corporate_actions", symbol, start=start, end=end,
        )

    async def dividends(
        self, symbol: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[dict]]:
        """Dividend events for one symbol between two ISO dates."""
        symbol = (symbol or "").strip()
        if not symbol:
            return MarketResult(error="empty_symbol")
        return await self._registry.fetch(
            Capability.DIVIDENDS, "dividends", symbol, start=start, end=end,
        )

    async def close(self) -> None:
        await self._registry.close()
