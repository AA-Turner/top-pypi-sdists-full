from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_smart_update_schedule import SiteSmartUpdateSchedule


T = TypeVar("T", bound="SiteSmartUpdateScheduleResponse")


@_attrs_define
class SiteSmartUpdateScheduleResponse:
    """
    Attributes:
        data (SiteSmartUpdateSchedule): A site's scheduled smart update (docs/1135 §8.1).
    """

    data: SiteSmartUpdateSchedule

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_smart_update_schedule import SiteSmartUpdateSchedule  # noqa: PLC0415

        d = dict(src_dict)
        data = SiteSmartUpdateSchedule.from_dict(d.pop("data"))

        site_smart_update_schedule_response = cls(
            data=data,
        )

        return site_smart_update_schedule_response
