from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteBotThrottleActive")


@_attrs_define
class SiteBotThrottleActive:
    """
    Attributes:
        started_at (datetime.datetime):
        hold_until (datetime.datetime):
        applied (bool): Our rule is on the site now.
        refused_count (int):
    """

    started_at: datetime.datetime
    hold_until: datetime.datetime
    applied: bool
    refused_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        started_at = self.started_at.isoformat()

        hold_until = self.hold_until.isoformat()

        applied = self.applied

        refused_count = self.refused_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "started_at": started_at,
                "hold_until": hold_until,
                "applied": applied,
                "refused_count": refused_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        hold_until = datetime.datetime.fromisoformat(d.pop("hold_until"))

        applied = d.pop("applied")

        refused_count = d.pop("refused_count")

        site_bot_throttle_active = cls(
            started_at=started_at,
            hold_until=hold_until,
            applied=applied,
            refused_count=refused_count,
        )

        site_bot_throttle_active.additional_properties = d
        return site_bot_throttle_active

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
