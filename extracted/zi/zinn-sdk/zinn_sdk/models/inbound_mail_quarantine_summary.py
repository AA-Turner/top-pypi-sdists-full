from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="InboundMailQuarantineSummary")


@_attrs_define
class InboundMailQuarantineSummary:
    """
    Attributes:
        window_hours (int):
        received (int):
        filed (int):
        awaiting_staff (int): Unroutable messages held for a person, across all time — not just the window.
        failed (int):
        recovered_by_reconcile (int): ⛔ An ALARM, not a score. Each one is a customer reply the provider accepted and
            the `email.received` webhook never delivered.
    """

    window_hours: int
    received: int
    filed: int
    awaiting_staff: int
    failed: int
    recovered_by_reconcile: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_hours = self.window_hours

        received = self.received

        filed = self.filed

        awaiting_staff = self.awaiting_staff

        failed = self.failed

        recovered_by_reconcile = self.recovered_by_reconcile

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_hours": window_hours,
                "received": received,
                "filed": filed,
                "awaiting_staff": awaiting_staff,
                "failed": failed,
                "recovered_by_reconcile": recovered_by_reconcile,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        window_hours = d.pop("window_hours")

        received = d.pop("received")

        filed = d.pop("filed")

        awaiting_staff = d.pop("awaiting_staff")

        failed = d.pop("failed")

        recovered_by_reconcile = d.pop("recovered_by_reconcile")

        inbound_mail_quarantine_summary = cls(
            window_hours=window_hours,
            received=received,
            filed=filed,
            awaiting_staff=awaiting_staff,
            failed=failed,
            recovered_by_reconcile=recovered_by_reconcile,
        )

        inbound_mail_quarantine_summary.additional_properties = d
        return inbound_mail_quarantine_summary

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
