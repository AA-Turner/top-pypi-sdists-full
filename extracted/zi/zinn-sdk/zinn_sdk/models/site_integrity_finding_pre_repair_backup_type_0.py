from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_integrity_finding_pre_repair_backup_type_0_scope import SiteIntegrityFindingPreRepairBackupType0Scope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_integrity_finding_pre_repair_backup_type_0_restore_type_0 import (
        SiteIntegrityFindingPreRepairBackupType0RestoreType0,
    )


T = TypeVar("T", bound="SiteIntegrityFindingPreRepairBackupType0")


@_attrs_define
class SiteIntegrityFindingPreRepairBackupType0:
    """Staff only. The backup taken on the box BEFORE this finding's automatic repair (`core`: wp-admin, wp-includes and
    the root PHP files; `db`: the database), and staff's restore of it (`POST .../restore_backup`). Null when no repair
    took one.

        Attributes:
            scope (SiteIntegrityFindingPreRepairBackupType0Scope | Unset):
            backup_dir (str | Unset):
            at (datetime.datetime | Unset):
            restore (None | SiteIntegrityFindingPreRepairBackupType0RestoreType0 | Unset):
    """

    scope: SiteIntegrityFindingPreRepairBackupType0Scope | Unset = UNSET
    backup_dir: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    restore: None | SiteIntegrityFindingPreRepairBackupType0RestoreType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_integrity_finding_pre_repair_backup_type_0_restore_type_0 import (
            SiteIntegrityFindingPreRepairBackupType0RestoreType0,  # noqa: PLC0415
        )

        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        backup_dir = self.backup_dir

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        restore: dict[str, Any] | None | Unset
        if isinstance(self.restore, Unset):
            restore = UNSET
        elif isinstance(self.restore, SiteIntegrityFindingPreRepairBackupType0RestoreType0):
            restore = self.restore.to_dict()
        else:
            restore = self.restore

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scope is not UNSET:
            field_dict["scope"] = scope
        if backup_dir is not UNSET:
            field_dict["backup_dir"] = backup_dir
        if at is not UNSET:
            field_dict["at"] = at
        if restore is not UNSET:
            field_dict["restore"] = restore

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_integrity_finding_pre_repair_backup_type_0_restore_type_0 import (
            SiteIntegrityFindingPreRepairBackupType0RestoreType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _scope = d.pop("scope", UNSET)
        scope: SiteIntegrityFindingPreRepairBackupType0Scope | Unset
        if isinstance(_scope, Unset):
            scope = UNSET
        else:
            scope = SiteIntegrityFindingPreRepairBackupType0Scope(_scope)

        backup_dir = d.pop("backup_dir", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        def _parse_restore(data: object) -> None | SiteIntegrityFindingPreRepairBackupType0RestoreType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                restore_type_0 = SiteIntegrityFindingPreRepairBackupType0RestoreType0.from_dict(data)

                return restore_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteIntegrityFindingPreRepairBackupType0RestoreType0 | Unset, data)

        restore = _parse_restore(d.pop("restore", UNSET))

        site_integrity_finding_pre_repair_backup_type_0 = cls(
            scope=scope,
            backup_dir=backup_dir,
            at=at,
            restore=restore,
        )

        site_integrity_finding_pre_repair_backup_type_0.additional_properties = d
        return site_integrity_finding_pre_repair_backup_type_0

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
