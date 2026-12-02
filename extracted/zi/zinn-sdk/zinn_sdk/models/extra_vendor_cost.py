from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extra_vendor_cost_ladder import ExtraVendorCostLadder

T = TypeVar("T", bound="ExtraVendorCost")


@_attrs_define
class ExtraVendorCost:
    """One recurring add-on, what the customer pays, what a supplier bills us, and which ladder its unpaid renewal climbs
    (W43-146, `docs/785`).

        Attributes:
            code (str):
            name (str):
            category (str):
            interval (str):
            is_public (bool):
            price_amount_minor (int): What the CUSTOMER pays per period, in integer minor units (§2.8).
            currency (str):
            vendor_cost_minor (int | None): What the SUPPLIER bills us per period. `null` is **unrecorded**, not free — and
                it is why `ladder` reads `grace`.
            vendor_cost_currency (str): The supplier's currency. Blank exactly when the cost is unrecorded.
            pass_through (bool): Derived — a recorded cost above zero. Never stored.
            ladder (ExtraVendorCostLadder): `instant` stops the add-on the moment a renewal declines; `grace` keeps the
                ordinary ladder and stops only when it is exhausted.
            live_recurring_purchases (int): How many customers are being billed monthly for this add-on right now — the
                blast radius of changing this row. Counted from the live charge, never from a purchase's status: a purchase can
                be `completed` with its recurrence long since cancelled, and on 2026-09-16 those two counts differed by an order
                of magnitude.
    """

    code: str
    name: str
    category: str
    interval: str
    is_public: bool
    price_amount_minor: int
    currency: str
    vendor_cost_minor: int | None
    vendor_cost_currency: str
    pass_through: bool
    ladder: ExtraVendorCostLadder
    live_recurring_purchases: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        category = self.category

        interval = self.interval

        is_public = self.is_public

        price_amount_minor = self.price_amount_minor

        currency = self.currency

        vendor_cost_minor: int | None
        vendor_cost_minor = self.vendor_cost_minor

        vendor_cost_currency = self.vendor_cost_currency

        pass_through = self.pass_through

        ladder = self.ladder.value

        live_recurring_purchases = self.live_recurring_purchases

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "category": category,
                "interval": interval,
                "is_public": is_public,
                "price_amount_minor": price_amount_minor,
                "currency": currency,
                "vendor_cost_minor": vendor_cost_minor,
                "vendor_cost_currency": vendor_cost_currency,
                "pass_through": pass_through,
                "ladder": ladder,
                "live_recurring_purchases": live_recurring_purchases,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        category = d.pop("category")

        interval = d.pop("interval")

        is_public = d.pop("is_public")

        price_amount_minor = d.pop("price_amount_minor")

        currency = d.pop("currency")

        def _parse_vendor_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vendor_cost_minor = _parse_vendor_cost_minor(d.pop("vendor_cost_minor"))

        vendor_cost_currency = d.pop("vendor_cost_currency")

        pass_through = d.pop("pass_through")

        ladder = ExtraVendorCostLadder(d.pop("ladder"))

        live_recurring_purchases = d.pop("live_recurring_purchases")

        extra_vendor_cost = cls(
            code=code,
            name=name,
            category=category,
            interval=interval,
            is_public=is_public,
            price_amount_minor=price_amount_minor,
            currency=currency,
            vendor_cost_minor=vendor_cost_minor,
            vendor_cost_currency=vendor_cost_currency,
            pass_through=pass_through,
            ladder=ladder,
            live_recurring_purchases=live_recurring_purchases,
        )

        extra_vendor_cost.additional_properties = d
        return extra_vendor_cost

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
