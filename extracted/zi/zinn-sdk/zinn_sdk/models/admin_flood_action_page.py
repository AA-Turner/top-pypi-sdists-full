from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_flood_action import AdminFloodAction
    from ..models.admin_flood_drill import AdminFloodDrill


T = TypeVar("T", bound="AdminFloodActionPage")


@_attrs_define
class AdminFloodActionPage:
    """
    Attributes:
        data (list[AdminFloodAction]):
        total (int):
        active (int): Protections in force now
        drills (list[AdminFloodDrill]): Flood drills running now (s1014 L04), whatever the filter.
        limit (int):
        offset (int):
    """

    data: list[AdminFloodAction]
    total: int
    active: int
    drills: list[AdminFloodDrill]
    limit: int
    offset: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        active = self.active

        drills = []
        for drills_item_data in self.drills:
            drills_item = drills_item_data.to_dict()
            drills.append(drills_item)

        limit = self.limit

        offset = self.offset

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "active": active,
                "drills": drills,
                "limit": limit,
                "offset": offset,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_flood_action import AdminFloodAction  # noqa: PLC0415
        from ..models.admin_flood_drill import AdminFloodDrill  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminFloodAction.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        active = d.pop("active")

        drills = []
        _drills = d.pop("drills")
        for drills_item_data in _drills:
            drills_item = AdminFloodDrill.from_dict(drills_item_data)

            drills.append(drills_item)

        limit = d.pop("limit")

        offset = d.pop("offset")

        admin_flood_action_page = cls(
            data=data,
            total=total,
            active=active,
            drills=drills,
            limit=limit,
            offset=offset,
        )

        admin_flood_action_page.additional_properties = d
        return admin_flood_action_page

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
