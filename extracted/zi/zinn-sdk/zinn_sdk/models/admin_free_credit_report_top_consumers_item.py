from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_free_credit_report_top_consumers_item_paid_item import (
        AdminFreeCreditReportTopConsumersItemPaidItem,
    )


T = TypeVar("T", bound="AdminFreeCreditReportTopConsumersItem")


@_attrs_define
class AdminFreeCreditReportTopConsumersItem:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        currency (str):
        granted_minor (int):
        consumed_minor (int):
        hours (int):
        cost_usd_minor (int):
        cost_unknown_hours (int):
        card_on_file (bool):
        paid (list[AdminFreeCreditReportTopConsumersItemPaidItem]):
        signals (list[str]): `shared_<kind>` (a trial fingerprint shared with another customer org), `guard_flagged` /
            `guard_blocked`, `no_card_hash` (a method with no card hash, e.g. Link), `used_up_never_paid`.
    """

    org_id: UUID
    name: str
    currency: str
    granted_minor: int
    consumed_minor: int
    hours: int
    cost_usd_minor: int
    cost_unknown_hours: int
    card_on_file: bool
    paid: list[AdminFreeCreditReportTopConsumersItemPaidItem]
    signals: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        name = self.name

        currency = self.currency

        granted_minor = self.granted_minor

        consumed_minor = self.consumed_minor

        hours = self.hours

        cost_usd_minor = self.cost_usd_minor

        cost_unknown_hours = self.cost_unknown_hours

        card_on_file = self.card_on_file

        paid = []
        for paid_item_data in self.paid:
            paid_item = paid_item_data.to_dict()
            paid.append(paid_item)

        signals = self.signals

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "name": name,
                "currency": currency,
                "granted_minor": granted_minor,
                "consumed_minor": consumed_minor,
                "hours": hours,
                "cost_usd_minor": cost_usd_minor,
                "cost_unknown_hours": cost_unknown_hours,
                "card_on_file": card_on_file,
                "paid": paid,
                "signals": signals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_report_top_consumers_item_paid_item import (
            AdminFreeCreditReportTopConsumersItemPaidItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        currency = d.pop("currency")

        granted_minor = d.pop("granted_minor")

        consumed_minor = d.pop("consumed_minor")

        hours = d.pop("hours")

        cost_usd_minor = d.pop("cost_usd_minor")

        cost_unknown_hours = d.pop("cost_unknown_hours")

        card_on_file = d.pop("card_on_file")

        paid = []
        _paid = d.pop("paid")
        for paid_item_data in _paid:
            paid_item = AdminFreeCreditReportTopConsumersItemPaidItem.from_dict(paid_item_data)

            paid.append(paid_item)

        signals = cast(list[str], d.pop("signals"))

        admin_free_credit_report_top_consumers_item = cls(
            org_id=org_id,
            name=name,
            currency=currency,
            granted_minor=granted_minor,
            consumed_minor=consumed_minor,
            hours=hours,
            cost_usd_minor=cost_usd_minor,
            cost_unknown_hours=cost_unknown_hours,
            card_on_file=card_on_file,
            paid=paid,
            signals=signals,
        )

        admin_free_credit_report_top_consumers_item.additional_properties = d
        return admin_free_credit_report_top_consumers_item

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
