from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteIntegrityFindingPreRepairBackupType0RestoreType0")


@_attrs_define
class SiteIntegrityFindingPreRepairBackupType0RestoreType0:
    """
    Attributes:
        ok (bool | Unset):
        error (str | Unset):
        replaced_kept_at (str | Unset): Where the live copy it replaced was kept.
        at (datetime.datetime | Unset):
    """

    ok: bool | Unset = UNSET
    error: str | Unset = UNSET
    replaced_kept_at: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        error = self.error

        replaced_kept_at = self.replaced_kept_at

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ok is not UNSET:
            field_dict["ok"] = ok
        if error is not UNSET:
            field_dict["error"] = error
        if replaced_kept_at is not UNSET:
            field_dict["replaced_kept_at"] = replaced_kept_at
        if at is not UNSET:
            field_dict["at"] = at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok", UNSET)

        error = d.pop("error", UNSET)

        replaced_kept_at = d.pop("replaced_kept_at", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        site_integrity_finding_pre_repair_backup_type_0_restore_type_0 = cls(
            ok=ok,
            error=error,
            replaced_kept_at=replaced_kept_at,
            at=at,
        )

        site_integrity_finding_pre_repair_backup_type_0_restore_type_0.additional_properties = d
        return site_integrity_finding_pre_repair_backup_type_0_restore_type_0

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
