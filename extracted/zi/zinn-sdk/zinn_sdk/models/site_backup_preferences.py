from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteBackupPreferences")


@_attrs_define
class SiteBackupPreferences:
    """
    Attributes:
        site_id (str):
        backup_hour_utc (int | None):
        extra_excludes (list[str]):
        platform_excludes (list[str]):
        max_excludes (int):
    """

    site_id: str
    backup_hour_utc: int | None
    extra_excludes: list[str]
    platform_excludes: list[str]
    max_excludes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = self.site_id

        backup_hour_utc: int | None
        backup_hour_utc = self.backup_hour_utc

        extra_excludes = self.extra_excludes

        platform_excludes = self.platform_excludes

        max_excludes = self.max_excludes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "backup_hour_utc": backup_hour_utc,
                "extra_excludes": extra_excludes,
                "platform_excludes": platform_excludes,
                "max_excludes": max_excludes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = d.pop("site_id")

        def _parse_backup_hour_utc(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        backup_hour_utc = _parse_backup_hour_utc(d.pop("backup_hour_utc"))

        extra_excludes = cast(list[str], d.pop("extra_excludes"))

        platform_excludes = cast(list[str], d.pop("platform_excludes"))

        max_excludes = d.pop("max_excludes")

        site_backup_preferences = cls(
            site_id=site_id,
            backup_hour_utc=backup_hour_utc,
            extra_excludes=extra_excludes,
            platform_excludes=platform_excludes,
            max_excludes=max_excludes,
        )

        site_backup_preferences.additional_properties = d
        return site_backup_preferences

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
