from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsControls")


@_attrs_define
class AdsControls:
    """
    Attributes:
        org_id (UUID):
        killed (bool):
        killed_at (datetime.datetime | None):
        daily_email (bool):
        report_email (bool): za-08: the weekly return-on-ad-spend e-mail (Mondays) and the monthly growth review (the
            1st) are sent. True until the customer switches them off.
        global_killed (bool):
    """

    org_id: UUID
    killed: bool
    killed_at: datetime.datetime | None
    daily_email: bool
    report_email: bool
    global_killed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        killed = self.killed

        killed_at: None | str
        if isinstance(self.killed_at, datetime.datetime):
            killed_at = self.killed_at.isoformat()
        else:
            killed_at = self.killed_at

        daily_email = self.daily_email

        report_email = self.report_email

        global_killed = self.global_killed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "killed": killed,
                "killed_at": killed_at,
                "daily_email": daily_email,
                "report_email": report_email,
                "global_killed": global_killed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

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

        daily_email = d.pop("daily_email")

        report_email = d.pop("report_email")

        global_killed = d.pop("global_killed")

        ads_controls = cls(
            org_id=org_id,
            killed=killed,
            killed_at=killed_at,
            daily_email=daily_email,
            report_email=report_email,
            global_killed=global_killed,
        )

        ads_controls.additional_properties = d
        return ads_controls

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
