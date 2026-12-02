from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_marketplace_listing_revenue_verification_response_200_status import (
    GetMarketplaceListingRevenueVerificationResponse200Status,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetMarketplaceListingRevenueVerificationResponse200")


@_attrs_define
class GetMarketplaceListingRevenueVerificationResponse200:
    """
    Attributes:
        status (GetMarketplaceListingRevenueVerificationResponse200Status):
        kept (bool | Unset):
        currency (str | Unset):
        payouts_12m_minor (int | None | Unset):
        payouts (int | None | Unset):
        mrr_minor (int | None | Unset): Monthly recurring revenue of active subscriptions; null when unknown.
        active_subscriptions (int | None | Unset):
        measured_at (datetime.datetime | None | Unset):
        failed_refreshes (int | Unset):
        last_error (str | Unset): A `refusal.marketplaceRevenue.<code>` code, or empty.
    """

    status: GetMarketplaceListingRevenueVerificationResponse200Status
    kept: bool | Unset = UNSET
    currency: str | Unset = UNSET
    payouts_12m_minor: int | None | Unset = UNSET
    payouts: int | None | Unset = UNSET
    mrr_minor: int | None | Unset = UNSET
    active_subscriptions: int | None | Unset = UNSET
    measured_at: datetime.datetime | None | Unset = UNSET
    failed_refreshes: int | Unset = UNSET
    last_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        kept = self.kept

        currency = self.currency

        payouts_12m_minor: int | None | Unset
        if isinstance(self.payouts_12m_minor, Unset):
            payouts_12m_minor = UNSET
        else:
            payouts_12m_minor = self.payouts_12m_minor

        payouts: int | None | Unset
        if isinstance(self.payouts, Unset):
            payouts = UNSET
        else:
            payouts = self.payouts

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

        measured_at: None | str | Unset
        if isinstance(self.measured_at, Unset):
            measured_at = UNSET
        elif isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        failed_refreshes = self.failed_refreshes

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if kept is not UNSET:
            field_dict["kept"] = kept
        if currency is not UNSET:
            field_dict["currency"] = currency
        if payouts_12m_minor is not UNSET:
            field_dict["payouts_12m_minor"] = payouts_12m_minor
        if payouts is not UNSET:
            field_dict["payouts"] = payouts
        if mrr_minor is not UNSET:
            field_dict["mrr_minor"] = mrr_minor
        if active_subscriptions is not UNSET:
            field_dict["active_subscriptions"] = active_subscriptions
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at
        if failed_refreshes is not UNSET:
            field_dict["failed_refreshes"] = failed_refreshes
        if last_error is not UNSET:
            field_dict["last_error"] = last_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = GetMarketplaceListingRevenueVerificationResponse200Status(d.pop("status"))

        kept = d.pop("kept", UNSET)

        currency = d.pop("currency", UNSET)

        def _parse_payouts_12m_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        payouts_12m_minor = _parse_payouts_12m_minor(d.pop("payouts_12m_minor", UNSET))

        def _parse_payouts(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        payouts = _parse_payouts(d.pop("payouts", UNSET))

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

        def _parse_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        measured_at = _parse_measured_at(d.pop("measured_at", UNSET))

        failed_refreshes = d.pop("failed_refreshes", UNSET)

        last_error = d.pop("last_error", UNSET)

        get_marketplace_listing_revenue_verification_response_200 = cls(
            status=status,
            kept=kept,
            currency=currency,
            payouts_12m_minor=payouts_12m_minor,
            payouts=payouts,
            mrr_minor=mrr_minor,
            active_subscriptions=active_subscriptions,
            measured_at=measured_at,
            failed_refreshes=failed_refreshes,
            last_error=last_error,
        )

        get_marketplace_listing_revenue_verification_response_200.additional_properties = d
        return get_marketplace_listing_revenue_verification_response_200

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
