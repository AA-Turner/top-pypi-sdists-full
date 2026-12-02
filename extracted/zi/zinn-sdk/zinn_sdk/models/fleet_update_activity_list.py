from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.fleet_update_event import FleetUpdateEvent
    from ..models.fleet_update_summary import FleetUpdateSummary
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="FleetUpdateActivityList")


@_attrs_define
class FleetUpdateActivityList:
    """Cursor-paginated. `summary` is present on the **first** page only, so the tiles describe the estate rather than
    changing as you scroll.

        Attributes:
            data (list[FleetUpdateEvent]):
            page (PageMeta):
            summary (FleetUpdateSummary | Unset): The tiles above the timeline. No count here is a bare zero.
    """

    data: list[FleetUpdateEvent]
    page: PageMeta
    summary: FleetUpdateSummary | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_update_event import FleetUpdateEvent  # noqa: PLC0415
        from ..models.fleet_update_summary import FleetUpdateSummary  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = FleetUpdateEvent.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        _summary = d.pop("summary", UNSET)
        summary: FleetUpdateSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = FleetUpdateSummary.from_dict(_summary)

        fleet_update_activity_list = cls(
            data=data,
            page=page,
            summary=summary,
        )

        fleet_update_activity_list.additional_properties = d
        return fleet_update_activity_list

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
