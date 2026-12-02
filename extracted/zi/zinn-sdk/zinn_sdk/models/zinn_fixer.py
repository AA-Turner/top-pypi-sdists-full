from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_fixer_stages_item import ZinnFixerStagesItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zinn_fixer_library_item import ZinnFixerLibraryItem
    from ..models.zinn_fixer_recent_item import ZinnFixerRecentItem
    from ..models.zinn_fixer_schedule import ZinnFixerSchedule


T = TypeVar("T", bound="ZinnFixer")


@_attrs_define
class ZinnFixer:
    """
    Attributes:
        enabled (bool):
        schedule (ZinnFixerSchedule):
        stages (list[ZinnFixerStagesItem]):
        library (list[ZinnFixerLibraryItem]):
        recent (list[ZinnFixerRecentItem]):
        updated_by (str | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    enabled: bool
    schedule: ZinnFixerSchedule
    stages: list[ZinnFixerStagesItem]
    library: list[ZinnFixerLibraryItem]
    recent: list[ZinnFixerRecentItem]
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        schedule = self.schedule.to_dict()

        stages = []
        for stages_item_data in self.stages:
            stages_item = stages_item_data.value
            stages.append(stages_item)

        library = []
        for library_item_data in self.library:
            library_item = library_item_data.to_dict()
            library.append(library_item)

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        updated_by = self.updated_by

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "schedule": schedule,
                "stages": stages,
                "library": library,
                "recent": recent,
            }
        )
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_fixer_library_item import ZinnFixerLibraryItem  # noqa: PLC0415
        from ..models.zinn_fixer_recent_item import ZinnFixerRecentItem  # noqa: PLC0415
        from ..models.zinn_fixer_schedule import ZinnFixerSchedule  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        schedule = ZinnFixerSchedule.from_dict(d.pop("schedule"))

        stages = []
        _stages = d.pop("stages")
        for stages_item_data in _stages:
            stages_item = ZinnFixerStagesItem(stages_item_data)

            stages.append(stages_item)

        library = []
        _library = d.pop("library")
        for library_item_data in _library:
            library_item = ZinnFixerLibraryItem.from_dict(library_item_data)

            library.append(library_item)

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = ZinnFixerRecentItem.from_dict(recent_item_data)

            recent.append(recent_item)

        updated_by = d.pop("updated_by", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        zinn_fixer = cls(
            enabled=enabled,
            schedule=schedule,
            stages=stages,
            library=library,
            recent=recent,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        zinn_fixer.additional_properties = d
        return zinn_fixer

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
