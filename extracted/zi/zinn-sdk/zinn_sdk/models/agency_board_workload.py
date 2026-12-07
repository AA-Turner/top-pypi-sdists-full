from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_board_workload_row import AgencyBoardWorkloadRow
    from ..models.agency_board_workload_unassigned import AgencyBoardWorkloadUnassigned


T = TypeVar("T", bound="AgencyBoardWorkload")


@_attrs_define
class AgencyBoardWorkload:
    """
    Attributes:
        items (list[AgencyBoardWorkloadRow]):
        unassigned (AgencyBoardWorkloadUnassigned):
        due_soon_days (int):
        logged_days (int):
        generated_at (datetime.datetime):
    """

    items: list[AgencyBoardWorkloadRow]
    unassigned: AgencyBoardWorkloadUnassigned
    due_soon_days: int
    logged_days: int
    generated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        unassigned = self.unassigned.to_dict()

        due_soon_days = self.due_soon_days

        logged_days = self.logged_days

        generated_at = self.generated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "unassigned": unassigned,
                "due_soon_days": due_soon_days,
                "logged_days": logged_days,
                "generated_at": generated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_workload_row import AgencyBoardWorkloadRow  # noqa: PLC0415
        from ..models.agency_board_workload_unassigned import AgencyBoardWorkloadUnassigned  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AgencyBoardWorkloadRow.from_dict(items_item_data)

            items.append(items_item)

        unassigned = AgencyBoardWorkloadUnassigned.from_dict(d.pop("unassigned"))

        due_soon_days = d.pop("due_soon_days")

        logged_days = d.pop("logged_days")

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        agency_board_workload = cls(
            items=items,
            unassigned=unassigned,
            due_soon_days=due_soon_days,
            logged_days=logged_days,
            generated_at=generated_at,
        )

        agency_board_workload.additional_properties = d
        return agency_board_workload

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
