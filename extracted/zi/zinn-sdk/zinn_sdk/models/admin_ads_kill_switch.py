from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAdsKillSwitch")


@_attrs_define
class AdminAdsKillSwitch:
    """
    Attributes:
        killed (bool):
        killed_at (datetime.datetime | None):
        killed_by (str):
    """

    killed: bool
    killed_at: datetime.datetime | None
    killed_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        killed = self.killed

        killed_at: None | str
        if isinstance(self.killed_at, datetime.datetime):
            killed_at = self.killed_at.isoformat()
        else:
            killed_at = self.killed_at

        killed_by = self.killed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "killed": killed,
                "killed_at": killed_at,
                "killed_by": killed_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        killed = d.pop("killed")

        def _parse_killed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                killed_at_type_0 = datetime.datetime.fromisoformat(data)

                return killed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        killed_at = _parse_killed_at(d.pop("killed_at"))

        killed_by = d.pop("killed_by")

        admin_ads_kill_switch = cls(
            killed=killed,
            killed_at=killed_at,
            killed_by=killed_by,
        )

        admin_ads_kill_switch.additional_properties = d
        return admin_ads_kill_switch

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
