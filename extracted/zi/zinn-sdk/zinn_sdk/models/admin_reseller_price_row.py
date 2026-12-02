from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminResellerPriceRow")


@_attrs_define
class AdminResellerPriceRow:
    """⛔⛔ `id` exists because `updateAdminResellerPrice` is keyed on it and **this row is the only thing that renders a
    price** (D14372). The row was built from a model row whose primary key it never emitted, so the edit had a passing
    test, a spec entry and a green build — and no screen could ever call it, because the form had nothing to put in the
    path.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            plan_code (str):
            plan_name (str):
            product_line (str):
            interval (str):
            currency (str):
            their_amount_minor (int): What the reseller charges their client, in minor units.
            wholesale_discount_bps (int):
            is_active (bool):
            list_amount_minor (int | None | Unset): Zinn®'s list price for the same plan/interval/currency. NULL when that
                combination is not priced — never 0, because "unpriced" and "free" are different facts and collapsing them
                prints a fictional 100% margin.
            their_cost_minor (int | None | Unset):
            margin_minor (int | None | Unset): their_amount - their_cost. May legitimately be NEGATIVE (a reseller may loss-
                lead), so it is never clamped.
    """

    id: UUID
    plan_code: str
    plan_name: str
    product_line: str
    interval: str
    currency: str
    their_amount_minor: int
    wholesale_discount_bps: int
    is_active: bool
    list_amount_minor: int | None | Unset = UNSET
    their_cost_minor: int | None | Unset = UNSET
    margin_minor: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        plan_code = self.plan_code

        plan_name = self.plan_name

        product_line = self.product_line

        interval = self.interval

        currency = self.currency

        their_amount_minor = self.their_amount_minor

        wholesale_discount_bps = self.wholesale_discount_bps

        is_active = self.is_active

        list_amount_minor: int | None | Unset
        if isinstance(self.list_amount_minor, Unset):
            list_amount_minor = UNSET
        else:
            list_amount_minor = self.list_amount_minor

        their_cost_minor: int | None | Unset
        if isinstance(self.their_cost_minor, Unset):
            their_cost_minor = UNSET
        else:
            their_cost_minor = self.their_cost_minor

        margin_minor: int | None | Unset
        if isinstance(self.margin_minor, Unset):
            margin_minor = UNSET
        else:
            margin_minor = self.margin_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "product_line": product_line,
                "interval": interval,
                "currency": currency,
                "their_amount_minor": their_amount_minor,
                "wholesale_discount_bps": wholesale_discount_bps,
                "is_active": is_active,
            }
        )
        if list_amount_minor is not UNSET:
            field_dict["list_amount_minor"] = list_amount_minor
        if their_cost_minor is not UNSET:
            field_dict["their_cost_minor"] = their_cost_minor
        if margin_minor is not UNSET:
            field_dict["margin_minor"] = margin_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        product_line = d.pop("product_line")

        interval = d.pop("interval")

        currency = d.pop("currency")

        their_amount_minor = d.pop("their_amount_minor")

        wholesale_discount_bps = d.pop("wholesale_discount_bps")

        is_active = d.pop("is_active")

        def _parse_list_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        list_amount_minor = _parse_list_amount_minor(d.pop("list_amount_minor", UNSET))

        def _parse_their_cost_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        their_cost_minor = _parse_their_cost_minor(d.pop("their_cost_minor", UNSET))

        def _parse_margin_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        margin_minor = _parse_margin_minor(d.pop("margin_minor", UNSET))

        admin_reseller_price_row = cls(
            id=id,
            plan_code=plan_code,
            plan_name=plan_name,
            product_line=product_line,
            interval=interval,
            currency=currency,
            their_amount_minor=their_amount_minor,
            wholesale_discount_bps=wholesale_discount_bps,
            is_active=is_active,
            list_amount_minor=list_amount_minor,
            their_cost_minor=their_cost_minor,
            margin_minor=margin_minor,
        )

        admin_reseller_price_row.additional_properties = d
        return admin_reseller_price_row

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
