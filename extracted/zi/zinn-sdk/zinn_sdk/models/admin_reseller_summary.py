from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminResellerSummary")


@_attrs_define
class AdminResellerSummary:
    """
    Attributes:
        reseller_count (int):
        with_gateway (int):
        without_gateway (int):
        active (int):
        pending (int):
        suspended (int):
        can_invoice (int):
        cannot_invoice (int):
        client_count (int):
        site_count (int):
        cannot_pay_us (int): Resellers holding a live programme with no way to pay Zinn®. ⚖️ This is the number the
            `ZinnAccountBillableWithoutPaymentMethod` alert carries — and that alert KEEPS PAGING: asked directly on
            2026-08-24 with three options, the owner chose "keep them paging as they are". The screen is not a replacement
            for it. A number on a dashboard and an alert on a phone answer different questions.
    """

    reseller_count: int
    with_gateway: int
    without_gateway: int
    active: int
    pending: int
    suspended: int
    can_invoice: int
    cannot_invoice: int
    client_count: int
    site_count: int
    cannot_pay_us: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reseller_count = self.reseller_count

        with_gateway = self.with_gateway

        without_gateway = self.without_gateway

        active = self.active

        pending = self.pending

        suspended = self.suspended

        can_invoice = self.can_invoice

        cannot_invoice = self.cannot_invoice

        client_count = self.client_count

        site_count = self.site_count

        cannot_pay_us = self.cannot_pay_us

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reseller_count": reseller_count,
                "with_gateway": with_gateway,
                "without_gateway": without_gateway,
                "active": active,
                "pending": pending,
                "suspended": suspended,
                "can_invoice": can_invoice,
                "cannot_invoice": cannot_invoice,
                "client_count": client_count,
                "site_count": site_count,
                "cannot_pay_us": cannot_pay_us,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reseller_count = d.pop("reseller_count")

        with_gateway = d.pop("with_gateway")

        without_gateway = d.pop("without_gateway")

        active = d.pop("active")

        pending = d.pop("pending")

        suspended = d.pop("suspended")

        can_invoice = d.pop("can_invoice")

        cannot_invoice = d.pop("cannot_invoice")

        client_count = d.pop("client_count")

        site_count = d.pop("site_count")

        cannot_pay_us = d.pop("cannot_pay_us")

        admin_reseller_summary = cls(
            reseller_count=reseller_count,
            with_gateway=with_gateway,
            without_gateway=without_gateway,
            active=active,
            pending=pending,
            suspended=suspended,
            can_invoice=can_invoice,
            cannot_invoice=cannot_invoice,
            client_count=client_count,
            site_count=site_count,
            cannot_pay_us=cannot_pay_us,
        )

        admin_reseller_summary.additional_properties = d
        return admin_reseller_summary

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
