from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetMarketplaceListingAmazonReportResponse200CurrentType0")


@_attrs_define
class GetMarketplaceListingAmazonReportResponse200CurrentType0:
    """
    Attributes:
        net_proceeds (int | Unset): Whole units of `currency`.
        net_proceeds_minor (int | Unset): Minor units of `currency`.
        currency (str | Unset):
        months (int | Unset):
        period_from (str | Unset): YYYY-MM
        period_to (str | Unset): YYYY-MM
        verified_at (datetime.datetime | Unset):
    """

    net_proceeds: int | Unset = UNSET
    net_proceeds_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    months: int | Unset = UNSET
    period_from: str | Unset = UNSET
    period_to: str | Unset = UNSET
    verified_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        net_proceeds = self.net_proceeds

        net_proceeds_minor = self.net_proceeds_minor

        currency = self.currency

        months = self.months

        period_from = self.period_from

        period_to = self.period_to

        verified_at: str | Unset = UNSET
        if not isinstance(self.verified_at, Unset):
            verified_at = self.verified_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if net_proceeds is not UNSET:
            field_dict["net_proceeds"] = net_proceeds
        if net_proceeds_minor is not UNSET:
            field_dict["net_proceeds_minor"] = net_proceeds_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if months is not UNSET:
            field_dict["months"] = months
        if period_from is not UNSET:
            field_dict["period_from"] = period_from
        if period_to is not UNSET:
            field_dict["period_to"] = period_to
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        net_proceeds = d.pop("net_proceeds", UNSET)

        net_proceeds_minor = d.pop("net_proceeds_minor", UNSET)

        currency = d.pop("currency", UNSET)

        months = d.pop("months", UNSET)

        period_from = d.pop("period_from", UNSET)

        period_to = d.pop("period_to", UNSET)

        _verified_at = d.pop("verified_at", UNSET)
        verified_at: datetime.datetime | Unset
        if isinstance(_verified_at, Unset):
            verified_at = UNSET
        else:
            verified_at = datetime.datetime.fromisoformat(_verified_at)

        get_marketplace_listing_amazon_report_response_200_current_type_0 = cls(
            net_proceeds=net_proceeds,
            net_proceeds_minor=net_proceeds_minor,
            currency=currency,
            months=months,
            period_from=period_from,
            period_to=period_to,
            verified_at=verified_at,
        )

        get_marketplace_listing_amazon_report_response_200_current_type_0.additional_properties = d
        return get_marketplace_listing_amazon_report_response_200_current_type_0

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
