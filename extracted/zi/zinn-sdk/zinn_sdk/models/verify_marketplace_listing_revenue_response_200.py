from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VerifyMarketplaceListingRevenueResponse200")


@_attrs_define
class VerifyMarketplaceListingRevenueResponse200:
    """
    Attributes:
        payouts_12m (int): Whole units of `currency` (US dollars).
        monthly_average (int):
        currency (str): Always USD, the display currency.
        payouts (int): How many payouts were counted.
        kept (bool):
        verified_at (datetime.datetime):
        account_currency (str | Unset):
        account_payouts_12m_minor (int | Unset): Minor units of `account_currency`.
        mrr_minor (int | None | Unset): Minor units of `account_currency`; null when unknown.
        active_subscriptions (int | None | Unset):
        mrr_note (str | Unset): Why MRR is unknown (`needsSubscriptionsRead`, `tooManySubscriptions`), or empty.
    """

    payouts_12m: int
    monthly_average: int
    currency: str
    payouts: int
    kept: bool
    verified_at: datetime.datetime
    account_currency: str | Unset = UNSET
    account_payouts_12m_minor: int | Unset = UNSET
    mrr_minor: int | None | Unset = UNSET
    active_subscriptions: int | None | Unset = UNSET
    mrr_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payouts_12m = self.payouts_12m

        monthly_average = self.monthly_average

        currency = self.currency

        payouts = self.payouts

        kept = self.kept

        verified_at = self.verified_at.isoformat()

        account_currency = self.account_currency

        account_payouts_12m_minor = self.account_payouts_12m_minor

        mrr_minor: int | None | Unset
        if isinstance(self.mrr_minor, Unset):
            mrr_minor = UNSET
        else:
            mrr_minor = self.mrr_minor

        active_subscriptions: int | None | Unset
        if isinstance(self.active_subscriptions, Unset):
            active_subscriptions = UNSET
        else:
            active_subscriptions = self.active_subscriptions

        mrr_note = self.mrr_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "payouts_12m": payouts_12m,
                "monthly_average": monthly_average,
                "currency": currency,
                "payouts": payouts,
                "kept": kept,
                "verified_at": verified_at,
            }
        )
        if account_currency is not UNSET:
            field_dict["account_currency"] = account_currency
        if account_payouts_12m_minor is not UNSET:
            field_dict["account_payouts_12m_minor"] = account_payouts_12m_minor
        if mrr_minor is not UNSET:
            field_dict["mrr_minor"] = mrr_minor
        if active_subscriptions is not UNSET:
            field_dict["active_subscriptions"] = active_subscriptions
        if mrr_note is not UNSET:
            field_dict["mrr_note"] = mrr_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        payouts_12m = d.pop("payouts_12m")

        monthly_average = d.pop("monthly_average")

        currency = d.pop("currency")

        payouts = d.pop("payouts")

        kept = d.pop("kept")

        verified_at = datetime.datetime.fromisoformat(d.pop("verified_at"))

        account_currency = d.pop("account_currency", UNSET)

        account_payouts_12m_minor = d.pop("account_payouts_12m_minor", UNSET)

        def _parse_mrr_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mrr_minor = _parse_mrr_minor(d.pop("mrr_minor", UNSET))

        def _parse_active_subscriptions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        active_subscriptions = _parse_active_subscriptions(d.pop("active_subscriptions", UNSET))

        mrr_note = d.pop("mrr_note", UNSET)

        verify_marketplace_listing_revenue_response_200 = cls(
            payouts_12m=payouts_12m,
            monthly_average=monthly_average,
            currency=currency,
            payouts=payouts,
            kept=kept,
            verified_at=verified_at,
            account_currency=account_currency,
            account_payouts_12m_minor=account_payouts_12m_minor,
            mrr_minor=mrr_minor,
            active_subscriptions=active_subscriptions,
            mrr_note=mrr_note,
        )

        verify_marketplace_listing_revenue_response_200.additional_properties = d
        return verify_marketplace_listing_revenue_response_200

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
