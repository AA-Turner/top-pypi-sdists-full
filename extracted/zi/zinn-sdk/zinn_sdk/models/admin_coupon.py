from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_coupon_kind import AdminCouponKind
from ..models.admin_coupon_scope import AdminCouponScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_coupon_discount_totals_item import AdminCouponDiscountTotalsItem


T = TypeVar("T", bound="AdminCoupon")


@_attrs_define
class AdminCoupon:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        code (str):
        kind (AdminCouponKind):
        eligible_products (list[str]):
        scope (AdminCouponScope):
        once_per_customer (bool):
        active (bool):
        created_at (datetime.datetime):
        redemption_count (int):
        discount_totals (list[AdminCouponDiscountTotalsItem]):
        percent_off (int | None | Unset):
        amount_off_minor (int | None | Unset):
        amount_off_currency (None | str | Unset):
        starts_at (datetime.datetime | None | Unset):
        ends_at (datetime.datetime | None | Unset):
        max_redemptions (int | None | Unset):
        attribution_source (str | Unset):
        description (str | Unset):
        created_by (str | Unset):
        deactivated_at (datetime.datetime | None | Unset):
    """

    id: UUID
    code: str
    kind: AdminCouponKind
    eligible_products: list[str]
    scope: AdminCouponScope
    once_per_customer: bool
    active: bool
    created_at: datetime.datetime
    redemption_count: int
    discount_totals: list[AdminCouponDiscountTotalsItem]
    percent_off: int | None | Unset = UNSET
    amount_off_minor: int | None | Unset = UNSET
    amount_off_currency: None | str | Unset = UNSET
    starts_at: datetime.datetime | None | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    max_redemptions: int | None | Unset = UNSET
    attribution_source: str | Unset = UNSET
    description: str | Unset = UNSET
    created_by: str | Unset = UNSET
    deactivated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        kind = self.kind.value

        eligible_products = self.eligible_products

        scope = self.scope.value

        once_per_customer = self.once_per_customer

        active = self.active

        created_at = self.created_at.isoformat()

        redemption_count = self.redemption_count

        discount_totals = []
        for discount_totals_item_data in self.discount_totals:
            discount_totals_item = discount_totals_item_data.to_dict()
            discount_totals.append(discount_totals_item)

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

        attribution_source = self.attribution_source

        description = self.description

        created_by = self.created_by

        deactivated_at: None | str | Unset
        if isinstance(self.deactivated_at, Unset):
            deactivated_at = UNSET
        elif isinstance(self.deactivated_at, datetime.datetime):
            deactivated_at = self.deactivated_at.isoformat()
        else:
            deactivated_at = self.deactivated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "kind": kind,
                "eligible_products": eligible_products,
                "scope": scope,
                "once_per_customer": once_per_customer,
                "active": active,
                "created_at": created_at,
                "redemption_count": redemption_count,
                "discount_totals": discount_totals,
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
        if attribution_source is not UNSET:
            field_dict["attribution_source"] = attribution_source
        if description is not UNSET:
            field_dict["description"] = description
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if deactivated_at is not UNSET:
            field_dict["deactivated_at"] = deactivated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_coupon_discount_totals_item import AdminCouponDiscountTotalsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        kind = AdminCouponKind(d.pop("kind"))

        eligible_products = cast(list[str], d.pop("eligible_products"))

        scope = AdminCouponScope(d.pop("scope"))

        once_per_customer = d.pop("once_per_customer")

        active = d.pop("active")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        redemption_count = d.pop("redemption_count")

        discount_totals = []
        _discount_totals = d.pop("discount_totals")
        for discount_totals_item_data in _discount_totals:
            discount_totals_item = AdminCouponDiscountTotalsItem.from_dict(discount_totals_item_data)

            discount_totals.append(discount_totals_item)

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

        attribution_source = d.pop("attribution_source", UNSET)

        description = d.pop("description", UNSET)

        created_by = d.pop("created_by", UNSET)

        def _parse_deactivated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deactivated_at_type_0 = datetime.datetime.fromisoformat(data)

                return deactivated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        deactivated_at = _parse_deactivated_at(d.pop("deactivated_at", UNSET))

        admin_coupon = cls(
            id=id,
            code=code,
            kind=kind,
            eligible_products=eligible_products,
            scope=scope,
            once_per_customer=once_per_customer,
            active=active,
            created_at=created_at,
            redemption_count=redemption_count,
            discount_totals=discount_totals,
            percent_off=percent_off,
            amount_off_minor=amount_off_minor,
            amount_off_currency=amount_off_currency,
            starts_at=starts_at,
            ends_at=ends_at,
            max_redemptions=max_redemptions,
            attribution_source=attribution_source,
            description=description,
            created_by=created_by,
            deactivated_at=deactivated_at,
        )

        admin_coupon.additional_properties = d
        return admin_coupon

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
