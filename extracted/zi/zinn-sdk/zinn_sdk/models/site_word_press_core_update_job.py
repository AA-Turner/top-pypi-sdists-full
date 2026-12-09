from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_word_press_core_update_job_state import SiteWordPressCoreUpdateJobState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_word_press_core_update_job_restore_point_type_0 import (
        SiteWordPressCoreUpdateJobRestorePointType0,
    )


T = TypeVar("T", bound="SiteWordPressCoreUpdateJob")


@_attrs_define
class SiteWordPressCoreUpdateJob:
    """
    Attributes:
        state (SiteWordPressCoreUpdateJobState):
        version (str | Unset):
        restore_point (None | SiteWordPressCoreUpdateJobRestorePointType0 | Unset):
        started_at (datetime.datetime | Unset):
        finished_at (datetime.datetime | Unset):
        error (str | Unset):
    """

    state: SiteWordPressCoreUpdateJobState
    version: str | Unset = UNSET
    restore_point: None | SiteWordPressCoreUpdateJobRestorePointType0 | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    finished_at: datetime.datetime | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_word_press_core_update_job_restore_point_type_0 import (
            SiteWordPressCoreUpdateJobRestorePointType0,  # noqa: PLC0415
        )

        state = self.state.value

        version = self.version

        restore_point: dict[str, Any] | None | Unset
        if isinstance(self.restore_point, Unset):
            restore_point = UNSET
        elif isinstance(self.restore_point, SiteWordPressCoreUpdateJobRestorePointType0):
            restore_point = self.restore_point.to_dict()
        else:
            restore_point = self.restore_point

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        finished_at: str | Unset = UNSET
        if not isinstance(self.finished_at, Unset):
            finished_at = self.finished_at.isoformat()

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )
        if version is not UNSET:
            field_dict["version"] = version
        if restore_point is not UNSET:
            field_dict["restore_point"] = restore_point
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_core_update_job_restore_point_type_0 import (
            SiteWordPressCoreUpdateJobRestorePointType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        state = SiteWordPressCoreUpdateJobState(d.pop("state"))

        version = d.pop("version", UNSET)

        def _parse_restore_point(data: object) -> None | SiteWordPressCoreUpdateJobRestorePointType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                restore_point_type_0 = SiteWordPressCoreUpdateJobRestorePointType0.from_dict(data)

                return restore_point_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteWordPressCoreUpdateJobRestorePointType0 | Unset, data)

        restore_point = _parse_restore_point(d.pop("restore_point", UNSET))

        _started_at = d.pop("started_at", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        _finished_at = d.pop("finished_at", UNSET)
        finished_at: datetime.datetime | Unset
        if isinstance(_finished_at, Unset):
            finished_at = UNSET
        else:
            finished_at = datetime.datetime.fromisoformat(_finished_at)

        error = d.pop("error", UNSET)

        site_word_press_core_update_job = cls(
            state=state,
            version=version,
            restore_point=restore_point,
            started_at=started_at,
            finished_at=finished_at,
            error=error,
        )

        site_word_press_core_update_job.additional_properties = d
        return site_word_press_core_update_job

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
