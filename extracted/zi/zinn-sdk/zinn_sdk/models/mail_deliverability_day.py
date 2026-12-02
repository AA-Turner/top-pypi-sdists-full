from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailDeliverabilityDay")


@_attrs_define
class MailDeliverabilityDay:
    """
    Attributes:
        messages_reported (int): Messages the receivers saw that claimed this domain.
        dmarc_failed (int): Of those, DMARC failures from our sending addresses.
        foreign_authenticated (int): DMARC failures from another service that authenticated as itself, not aligned with
            this domain.
        day (datetime.date):
    """

    messages_reported: int
    dmarc_failed: int
    foreign_authenticated: int
    day: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        messages_reported = self.messages_reported

        dmarc_failed = self.dmarc_failed

        foreign_authenticated = self.foreign_authenticated

        day = self.day.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "messages_reported": messages_reported,
                "dmarc_failed": dmarc_failed,
                "foreign_authenticated": foreign_authenticated,
                "day": day,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        messages_reported = d.pop("messages_reported")

        dmarc_failed = d.pop("dmarc_failed")

        foreign_authenticated = d.pop("foreign_authenticated")

        day = datetime.date.fromisoformat(d.pop("day"))

        mail_deliverability_day = cls(
            messages_reported=messages_reported,
            dmarc_failed=dmarc_failed,
            foreign_authenticated=foreign_authenticated,
            day=day,
        )

        mail_deliverability_day.additional_properties = d
        return mail_deliverability_day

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
