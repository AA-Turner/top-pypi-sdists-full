from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verified_revenue_provider import MarketplaceVerifiedRevenueProvider
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerifiedRevenue")


@_attrs_define
class MarketplaceVerifiedRevenue:
    """s1014 L69 (Q6) — monthly recurring revenue of the business's ACTIVE Stripe subscriptions, read by Zinn® with the
    seller's read-only key and normalised to a month. `mrr_minor` is in the Stripe account's own `currency`;
    `mrr_usd_minor` is the same converted to US dollars at the marketplace's exchange rate (`rate` units of `currency`
    per dollar), or null when no current rate exists. `kept_verified` is true while the seller keeps it refreshed
    weekly. An empty object when there is no reading with a known MRR.

        Attributes:
            provider (MarketplaceVerifiedRevenueProvider | Unset):
            currency (str | Unset):
            mrr_minor (int | Unset):
            mrr_usd_minor (int | None | Unset):
            rate (None | str | Unset):
            active_subscriptions (int | None | Unset):
            kept_verified (bool | Unset):
            measured_at (datetime.datetime | Unset):
    """

    provider: MarketplaceVerifiedRevenueProvider | Unset = UNSET
    currency: str | Unset = UNSET
    mrr_minor: int | Unset = UNSET
    mrr_usd_minor: int | None | Unset = UNSET
    rate: None | str | Unset = UNSET
    active_subscriptions: int | None | Unset = UNSET
    kept_verified: bool | Unset = UNSET
    measured_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider: str | Unset = UNSET
        if not isinstance(self.provider, Unset):
            provider = self.provider.value

        currency = self.currency

        mrr_minor = self.mrr_minor

        mrr_usd_minor: int | None | Unset
        if isinstance(self.mrr_usd_minor, Unset):
            mrr_usd_minor = UNSET
        else:
            mrr_usd_minor = self.mrr_usd_minor

        rate: None | str | Unset
        if isinstance(self.rate, Unset):
            rate = UNSET
        else:
            rate = self.rate

        active_subscriptions: int | None | Unset
        if isinstance(self.active_subscriptions, Unset):
            active_subscriptions = UNSET
        else:
            active_subscriptions = self.active_subscriptions

        kept_verified = self.kept_verified

        measured_at: str | Unset = UNSET
        if not isinstance(self.measured_at, Unset):
            measured_at = self.measured_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if provider is not UNSET:
            field_dict["provider"] = provider
        if currency is not UNSET:
            field_dict["currency"] = currency
        if mrr_minor is not UNSET:
            field_dict["mrr_minor"] = mrr_minor
        if mrr_usd_minor is not UNSET:
            field_dict["mrr_usd_minor"] = mrr_usd_minor
        if rate is not UNSET:
            field_dict["rate"] = rate
        if active_subscriptions is not UNSET:
            field_dict["active_subscriptions"] = active_subscriptions
        if kept_verified is not UNSET:
            field_dict["kept_verified"] = kept_verified
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _provider = d.pop("provider", UNSET)
        provider: MarketplaceVerifiedRevenueProvider | Unset
        if isinstance(_provider, Unset):
            provider = UNSET
        else:
            provider = MarketplaceVerifiedRevenueProvider(_provider)

        currency = d.pop("currency", UNSET)

        mrr_minor = d.pop("mrr_minor", UNSET)

        def _parse_mrr_usd_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mrr_usd_minor = _parse_mrr_usd_minor(d.pop("mrr_usd_minor", UNSET))

        def _parse_rate(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        rate = _parse_rate(d.pop("rate", UNSET))

        def _parse_active_subscriptions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        active_subscriptions = _parse_active_subscriptions(d.pop("active_subscriptions", UNSET))

        kept_verified = d.pop("kept_verified", UNSET)

        _measured_at = d.pop("measured_at", UNSET)
        measured_at: datetime.datetime | Unset
        if isinstance(_measured_at, Unset):
            measured_at = UNSET
        else:
            measured_at = datetime.datetime.fromisoformat(_measured_at)

        marketplace_verified_revenue = cls(
            provider=provider,
            currency=currency,
            mrr_minor=mrr_minor,
            mrr_usd_minor=mrr_usd_minor,
            rate=rate,
            active_subscriptions=active_subscriptions,
            kept_verified=kept_verified,
            measured_at=measured_at,
        )

        marketplace_verified_revenue.additional_properties = d
        return marketplace_verified_revenue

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
