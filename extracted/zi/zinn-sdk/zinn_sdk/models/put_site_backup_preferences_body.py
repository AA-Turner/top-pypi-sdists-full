from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PutSiteBackupPreferencesBody")


@_attrs_define
class PutSiteBackupPreferencesBody:
    """
    Attributes:
        backup_hour_utc (int | None | Unset):
        extra_excludes (list[str] | Unset):
    """

    backup_hour_utc: int | None | Unset = UNSET
    extra_excludes: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        backup_hour_utc: int | None | Unset
        if isinstance(self.backup_hour_utc, Unset):
            backup_hour_utc = UNSET
        else:
            backup_hour_utc = self.backup_hour_utc

        extra_excludes: list[str] | Unset = UNSET
        if not isinstance(self.extra_excludes, Unset):
            extra_excludes = self.extra_excludes

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if backup_hour_utc is not UNSET:
            field_dict["backup_hour_utc"] = backup_hour_utc
        if extra_excludes is not UNSET:
            field_dict["extra_excludes"] = extra_excludes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_backup_hour_utc(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        backup_hour_utc = _parse_backup_hour_utc(d.pop("backup_hour_utc", UNSET))

        extra_excludes = cast(list[str], d.pop("extra_excludes", UNSET))

        put_site_backup_preferences_body = cls(
            backup_hour_utc=backup_hour_utc,
            extra_excludes=extra_excludes,
        )

        return put_site_backup_preferences_body
