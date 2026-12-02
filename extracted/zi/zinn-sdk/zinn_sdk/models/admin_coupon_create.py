from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_coupon_create_kind import AdminCouponCreateKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCouponCreate")


@_attrs_define
class AdminCouponCreate:
    """
    Attributes:
        code (str):  Example: DAVIDIBIZA20.
        kind (AdminCouponCreateKind):
        eligible_products (list[str]):  Example: ['hosting:*', 'seo:*'].
        percent_off (int | None | Unset):
        amount_off_minor (int | None | Unset):
        amount_off_currency (None | str | Unset):
        starts_at (datetime.datetime | None | Unset):
        ends_at (datetime.datetime | None | Unset):
        max_redemptions (int | None | Unset):
        once_per_customer (bool | Unset):
        attribution_source (str | Unset):  Example: davidibiza.
        description (str | Unset):
    """

    code: str
    kind: AdminCouponCreateKind
    eligible_products: list[str]
    percent_off: int | None | Unset = UNSET
    amount_off_minor: int | None | Unset = UNSET
    amount_off_currency: None | str | Unset = UNSET
    starts_at: datetime.datetime | None | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    max_redemptions: int | None | Unset = UNSET
    once_per_customer: bool | Unset = UNSET
    attribution_source: str | Unset = UNSET
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        kind = self.kind.value

        eligible_products = self.eligible_products

        percent_off: int | None | Unset
        if isinstance(self.percent_off, Unset):
            percent_off = UNSET
        else:
            percent_off = self.percent_off

        amount_off_minor: int | None | Unset
        if isinstance(self.amount_off_minor, Unset):
            amount_off_minor = UNSET
        else:
            amount_off_minor = self.amount_off_minor

        amount_off_currency: None | str | Unset
        if isinstance(self.amount_off_currency, Unset):
            amount_off_currency = UNSET
        else:
            amount_off_currency = self.amount_off_currency

        starts_at: None | str | Unset
        if isinstance(self.starts_at, Unset):
            starts_at = UNSET
        elif isinstance(self.starts_at, datetime.datetime):
            starts_at = self.starts_at.isoformat()
        else:
            starts_at = self.starts_at

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        elif isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        max_redemptions: int | None | Unset
        if isinstance(self.max_redemptions, Unset):
            max_redemptions = UNSET
        else:
            max_redemptions = self.max_redemptions

        once_per_customer = self.once_per_customer

        attribution_source = self.attribution_source

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "kind": kind,
                "eligible_products": eligible_products,
            }
        )
        if percent_off is not UNSET:
            field_dict["percent_off"] = percent_off
        if amount_off_minor is not UNSET:
            field_dict["amount_off_minor"] = amount_off_minor
        if amount_off_currency is not UNSET:
            field_dict["amount_off_currency"] = amount_off_currency
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if max_redemptions is not UNSET:
            field_dict["max_redemptions"] = max_redemptions
        if once_per_customer is not UNSET:
            field_dict["once_per_customer"] = once_per_customer
        if attribution_source is not UNSET:
            field_dict["attribution_source"] = attribution_source
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        kind = AdminCouponCreateKind(d.pop("kind"))

        eligible_products = cast(list[str], d.pop("eligible_products"))

        def _parse_percent_off(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        percent_off = _parse_percent_off(d.pop("percent_off", UNSET))

        def _parse_amount_off_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_off_minor = _parse_amount_off_minor(d.pop("amount_off_minor", UNSET))

        def _parse_amount_off_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        amount_off_currency = _parse_amount_off_currency(d.pop("amount_off_currency", UNSET))

        def _parse_starts_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        starts_at = _parse_starts_at(d.pop("starts_at", UNSET))

        def _parse_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ends_at = _parse_ends_at(d.pop("ends_at", UNSET))

        def _parse_max_redemptions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_redemptions = _parse_max_redemptions(d.pop("max_redemptions", UNSET))

        once_per_customer = d.pop("once_per_customer", UNSET)

        attribution_source = d.pop("attribution_source", UNSET)

        description = d.pop("description", UNSET)

        admin_coupon_create = cls(
            code=code,
            kind=kind,
            eligible_products=eligible_products,
            percent_off=percent_off,
            amount_off_minor=amount_off_minor,
            amount_off_currency=amount_off_currency,
            starts_at=starts_at,
            ends_at=ends_at,
            max_redemptions=max_redemptions,
            once_per_customer=once_per_customer,
            attribution_source=attribution_source,
            description=description,
        )

        admin_coupon_create.additional_properties = d
        return admin_coupon_create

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
