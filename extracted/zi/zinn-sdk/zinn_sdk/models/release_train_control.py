from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.release_train_control_timing import ReleaseTrainControlTiming

T = TypeVar("T", bound="ReleaseTrainControl")


@_attrs_define
class ReleaseTrainControl:
    """The release train's settings (one row). See `getFleetReleaseTrains`.

    Attributes:
        enabled (bool):
        timing (ReleaseTrainControlTiming):
        window (str): UTC `HH:MM-HH:MM`, used with `quiet_window`.
        soak_minutes (int):
        canary_host (str):
        never_first (list[str]):
        excluded_hosts (list[str]):
        status_page (bool):
        updated_at (datetime.datetime | None):
        updated_by (str):
    """

    enabled: bool
    timing: ReleaseTrainControlTiming
    window: str
    soak_minutes: int
    canary_host: str
    never_first: list[str]
    excluded_hosts: list[str]
    status_page: bool
    updated_at: datetime.datetime | None
    updated_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        timing = self.timing.value

        window = self.window

        soak_minutes = self.soak_minutes

        canary_host = self.canary_host

        never_first = self.never_first

        excluded_hosts = self.excluded_hosts

        status_page = self.status_page

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        updated_by = self.updated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "timing": timing,
                "window": window,
                "soak_minutes": soak_minutes,
                "canary_host": canary_host,
                "never_first": never_first,
                "excluded_hosts": excluded_hosts,
                "status_page": status_page,
                "updated_at": updated_at,
                "updated_by": updated_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        timing = ReleaseTrainControlTiming(d.pop("timing"))

        window = d.pop("window")

        soak_minutes = d.pop("soak_minutes")

        canary_host = d.pop("canary_host")

        never_first = cast(list[str], d.pop("never_first"))

        excluded_hosts = cast(list[str], d.pop("excluded_hosts"))

        status_page = d.pop("status_page")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        updated_by = d.pop("updated_by")

        release_train_control = cls(
            enabled=enabled,
            timing=timing,
            window=window,
            soak_minutes=soak_minutes,
            canary_host=canary_host,
            never_first=never_first,
            excluded_hosts=excluded_hosts,
            status_page=status_page,
            updated_at=updated_at,
            updated_by=updated_by,
        )

        release_train_control.additional_properties = d
        return release_train_control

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
