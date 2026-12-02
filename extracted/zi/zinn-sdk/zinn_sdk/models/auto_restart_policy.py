from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AutoRestartPolicy")


@_attrs_define
class AutoRestartPolicy:
    """The auto-restart budget, per service per site.

    Attributes:
        enabled (bool): Whether the sweep restarts anything. `false` stops the platform acting and never stops it
            looking.
        max_restarts (int):
        window_minutes (int):
        updated_at (datetime.datetime | None):
        updated_by (str):
    """

    enabled: bool
    max_restarts: int
    window_minutes: int
    updated_at: datetime.datetime | None
    updated_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        max_restarts = self.max_restarts

        window_minutes = self.window_minutes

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
                "maxRestarts": max_restarts,
                "windowMinutes": window_minutes,
                "updatedAt": updated_at,
                "updatedBy": updated_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        max_restarts = d.pop("maxRestarts")

        window_minutes = d.pop("windowMinutes")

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

        updated_at = _parse_updated_at(d.pop("updatedAt"))

        updated_by = d.pop("updatedBy")

        auto_restart_policy = cls(
            enabled=enabled,
            max_restarts=max_restarts,
            window_minutes=window_minutes,
            updated_at=updated_at,
            updated_by=updated_by,
        )

        auto_restart_policy.additional_properties = d
        return auto_restart_policy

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
