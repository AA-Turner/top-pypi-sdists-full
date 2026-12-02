from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_addon_group import OrderAddonGroup
from ..models.order_addon_interval import OrderAddonInterval

T = TypeVar("T", bound="OrderAddon")


@_attrs_define
class OrderAddon:
    """
    Attributes:
        group (OrderAddonGroup): The checkout section this add-on is listed under, in this display order
            (`extras.checkout_offer.ADDON_GROUPS`). `your_site` holds the add-ons made for the plan's own application
            (Moodle's updates on a Moodle plan); `other` only for an add-on not yet classified.
        code (str):
        name (str):
        description (str):
        category (str): The stable slug the fulfilment workflow dispatches on.
        interval (OrderAddonInterval): Whether this is a one-off charge or a recurring subscription (`annual`: billed
            once a year, e.g. automatic application updates). Branch on it — a running total that adds a monthly addon to a
            one-off domain registration without saying which is which is a number the customer cannot check.
        amount_minor (int):
        currency (str):
        sla_hours (int | None): Elapsed-time SLA for an automated service; `null` where there is no committed one. A
            database optimisation does not care that it is Sunday.
        sla_business_days (int | None): The same promise in **working days**, for a service a person performs, and it
            **wins** over `sla_hours` when both are set. Two fields because they measure different things — telling a Friday
            buyer their hand-built speed-up is due on Sunday is not a rounding error.
    """

    group: OrderAddonGroup
    code: str
    name: str
    description: str
    category: str
    interval: OrderAddonInterval
    amount_minor: int
    currency: str
    sla_hours: int | None
    sla_business_days: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        group = self.group.value

        code = self.code

        name = self.name

        description = self.description

        category = self.category

        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        sla_hours: int | None
        sla_hours = self.sla_hours

        sla_business_days: int | None
        sla_business_days = self.sla_business_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "group": group,
                "code": code,
                "name": name,
                "description": description,
                "category": category,
                "interval": interval,
                "amount_minor": amount_minor,
                "currency": currency,
                "sla_hours": sla_hours,
                "sla_business_days": sla_business_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        group = OrderAddonGroup(d.pop("group"))

        code = d.pop("code")

        name = d.pop("name")

        description = d.pop("description")

        category = d.pop("category")

        interval = OrderAddonInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        def _parse_sla_hours(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sla_hours = _parse_sla_hours(d.pop("sla_hours"))

        def _parse_sla_business_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sla_business_days = _parse_sla_business_days(d.pop("sla_business_days"))

        order_addon = cls(
            group=group,
            code=code,
            name=name,
            description=description,
            category=category,
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
            sla_hours=sla_hours,
            sla_business_days=sla_business_days,
        )

        order_addon.additional_properties = d
        return order_addon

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
