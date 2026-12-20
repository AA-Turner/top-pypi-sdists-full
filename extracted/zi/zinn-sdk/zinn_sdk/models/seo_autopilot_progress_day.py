from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotProgressDay")


@_attrs_define
class SeoAutopilotProgressDay:
    """
    Attributes:
        date (datetime.date):
        submitted (int):
        approved (int):
        live (int):
    """

    date: datetime.date
    submitted: int
    approved: int
    live: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date = self.date.isoformat()

        submitted = self.submitted

        approved = self.approved

        live = self.live

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "date": date,
                "submitted": submitted,
                "approved": approved,
                "live": live,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        date = datetime.date.fromisoformat(d.pop("date"))

        submitted = d.pop("submitted")

        approved = d.pop("approved")

        live = d.pop("live")

        seo_autopilot_progress_day = cls(
            date=date,
            submitted=submitted,
            approved=approved,
            live=live,
        )

        seo_autopilot_progress_day.additional_properties = d
        return seo_autopilot_progress_day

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
