from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_integrity_finding_deep_clean_type_0_undo_type_0 import (
        SiteIntegrityFindingDeepCleanType0UndoType0,
    )


T = TypeVar("T", bound="SiteIntegrityFindingDeepCleanType0")


@_attrs_define
class SiteIntegrityFindingDeepCleanType0:
    """Staff only. The last deep clean of this finding (V1 clean2's file half): the backup it took first, what it changed,
    the home page status before and after, whether the box put the files back by itself, and staff's undo. Null when
    none ran.

        Attributes:
            ok (bool | Unset):
            error (str | Unset):
            backup_dir (str | Unset):
            stripped (int | Unset): Files whose injected blocks were cut out.
            maze (int | Unset): Defacer drop files moved out.
            status_before (int | Unset):
            status_after (int | Unset):
            undone (bool | Unset):
            at (datetime.datetime | Unset):
            undo (None | SiteIntegrityFindingDeepCleanType0UndoType0 | Unset):
    """

    ok: bool | Unset = UNSET
    error: str | Unset = UNSET
    backup_dir: str | Unset = UNSET
    stripped: int | Unset = UNSET
    maze: int | Unset = UNSET
    status_before: int | Unset = UNSET
    status_after: int | Unset = UNSET
    undone: bool | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    undo: None | SiteIntegrityFindingDeepCleanType0UndoType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_integrity_finding_deep_clean_type_0_undo_type_0 import (
            SiteIntegrityFindingDeepCleanType0UndoType0,  # noqa: PLC0415
        )

        ok = self.ok

        error = self.error

        backup_dir = self.backup_dir

        stripped = self.stripped

        maze = self.maze

        status_before = self.status_before

        status_after = self.status_after

        undone = self.undone

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        undo: dict[str, Any] | None | Unset
        if isinstance(self.undo, Unset):
            undo = UNSET
        elif isinstance(self.undo, SiteIntegrityFindingDeepCleanType0UndoType0):
            undo = self.undo.to_dict()
        else:
            undo = self.undo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ok is not UNSET:
            field_dict["ok"] = ok
        if error is not UNSET:
            field_dict["error"] = error
        if backup_dir is not UNSET:
            field_dict["backup_dir"] = backup_dir
        if stripped is not UNSET:
            field_dict["stripped"] = stripped
        if maze is not UNSET:
            field_dict["maze"] = maze
        if status_before is not UNSET:
            field_dict["status_before"] = status_before
        if status_after is not UNSET:
            field_dict["status_after"] = status_after
        if undone is not UNSET:
            field_dict["undone"] = undone
        if at is not UNSET:
            field_dict["at"] = at
        if undo is not UNSET:
            field_dict["undo"] = undo

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_integrity_finding_deep_clean_type_0_undo_type_0 import (
            SiteIntegrityFindingDeepCleanType0UndoType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        ok = d.pop("ok", UNSET)

        error = d.pop("error", UNSET)

        backup_dir = d.pop("backup_dir", UNSET)

        stripped = d.pop("stripped", UNSET)

        maze = d.pop("maze", UNSET)

        status_before = d.pop("status_before", UNSET)

        status_after = d.pop("status_after", UNSET)

        undone = d.pop("undone", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        def _parse_undo(data: object) -> None | SiteIntegrityFindingDeepCleanType0UndoType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                undo_type_0 = SiteIntegrityFindingDeepCleanType0UndoType0.from_dict(data)

                return undo_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteIntegrityFindingDeepCleanType0UndoType0 | Unset, data)

        undo = _parse_undo(d.pop("undo", UNSET))

        site_integrity_finding_deep_clean_type_0 = cls(
            ok=ok,
            error=error,
            backup_dir=backup_dir,
            stripped=stripped,
            maze=maze,
            status_before=status_before,
            status_after=status_after,
            undone=undone,
            at=at,
            undo=undo,
        )

        site_integrity_finding_deep_clean_type_0.additional_properties = d
        return site_integrity_finding_deep_clean_type_0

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
