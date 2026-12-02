from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerRegistrantReminderRecorded")


@_attrs_define
class PartnerRegistrantReminderRecorded:
    """
    Attributes:
        recorded (bool):
        reports_for_deadline (int): How many reminders you have reported for this e-mail and deadline.
    """

    recorded: bool
    reports_for_deadline: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recorded = self.recorded

        reports_for_deadline = self.reports_for_deadline

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recorded": recorded,
                "reports_for_deadline": reports_for_deadline,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recorded = d.pop("recorded")

        reports_for_deadline = d.pop("reports_for_deadline")

        partner_registrant_reminder_recorded = cls(
            recorded=recorded,
            reports_for_deadline=reports_for_deadline,
        )

        partner_registrant_reminder_recorded.additional_properties = d
        return partner_registrant_reminder_recorded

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
