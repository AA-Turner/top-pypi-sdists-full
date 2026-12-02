from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fx_rate_rounding import FxRateRounding
from ..types import UNSET, Unset

T = TypeVar("T", bound="FxRate")


@_attrs_define
class FxRate:
    """One currency's current exchange rate vs the USD base (docs/29 §1). Platform reference data — the rate the stored
    per-currency prices were derived from.

        Attributes:
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            base (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            rate_vs_usd (str): How many units of `currency` one unit of `base` buys — a **string** decimal, never a JSON
                float, so no floating-point value represents the rate (§2.8). Example: 0.9200000000.
            fetched_at (datetime.datetime): When the feed produced this rate — the "as of" a price locks against.
            decimals (int): ISO-4217 minor-unit digits for `currency` — 2 for USD/EUR, 0 for JPY/KRW/VND. From the currency
                registry, **not** the feed. Drives integer minor-unit maths (§2.8) on both sides: a client that hardcodes `/100`
                over-states a JPY price 100×. (ISO also defines 3-digit currencies — BHD/KWD/OMR/… — and two 4-digit index
                units, hence the range; none are enabled for sale today.) Example: 2.
            rounding (FxRateRounding): The charm-rounding rule to apply to a converted price so it stays stable and "nice"
                (docs/29 §2). Mirrors `engine.registries.currency.RoundingRule` exactly — one spelling, both sides (docs/45
                §3.1).

                This is the rule the engine applies when converting a USD base price **into** `currency`, which is not always
                the same as that currency's catalogue charm-rounding style: for the base currency itself the engine applies
                none, so USD publishes `exact` here while its registry entry stays `charm_99` for domain/TLD sell pricing. See
                docs/45 §3.1-a.

                **The exact algorithm, because a client that guesses it will disagree with the engine on real prices.** Given a
                USD base amount in minor units `usd_minor`, compute `major = (usd_minor / 100) * rate_vs_usd` as an exact
                decimal (never a float, §2.8), then:

                1. **If `major <= 0`, the result is 0** — for *every* rule, including `charm_99`. A free or fully-discounted
                line stays free. Skipping this clamp is the single most likely divergence: naive charm-rounding turns `0.00`
                into `0.99`, printing a charge on a free item.
                2. `exact` — use `major` unchanged.
                3. `charm_99` — round `major` half-up to a whole number; **if that is less than 1, use 1**; then subtract
                `0.01`. (So a positive amount never charm-rounds below `0.99`.)
                4. `nearest_N` (`N` = 1, 10, 100, 1000) — round `major / N` half-up to a whole number and multiply back by `N`;
                **if the result is less than `N`, use `N`**. (So a positive amount never rounds down to zero.)
                5. Finally multiply by `10 ** decimals` and round half-up to an integer — that is the price in `currency`'s
                minor units.

                Both clamps in 3 and 4 exist so a tiny converted amount can never round down to nothing and be given away. Round
                **half-up** throughout, not banker's rounding. Example: charm_99.
            provider (str | Unset): The FX feed that produced this rate (e.g. `exchangerate_api`, `frankfurter`). Example:
                exchangerate_api.
    """

    currency: str
    base: str
    rate_vs_usd: str
    fetched_at: datetime.datetime
    decimals: int
    rounding: FxRateRounding
    provider: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        base = self.base

        rate_vs_usd = self.rate_vs_usd

        fetched_at = self.fetched_at.isoformat()

        decimals = self.decimals

        rounding = self.rounding.value

        provider = self.provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "base": base,
                "rate_vs_usd": rate_vs_usd,
                "fetched_at": fetched_at,
                "decimals": decimals,
                "rounding": rounding,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        base = d.pop("base")

        rate_vs_usd = d.pop("rate_vs_usd")

        fetched_at = datetime.datetime.fromisoformat(d.pop("fetched_at"))

        decimals = d.pop("decimals")

        rounding = FxRateRounding(d.pop("rounding"))

        provider = d.pop("provider", UNSET)

        fx_rate = cls(
            currency=currency,
            base=base,
            rate_vs_usd=rate_vs_usd,
            fetched_at=fetched_at,
            decimals=decimals,
            rounding=rounding,
            provider=provider,
        )

        fx_rate.additional_properties = d
        return fx_rate

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
