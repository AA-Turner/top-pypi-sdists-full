from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_panel_card import AdminPanelCard
    from ..models.admin_panel_choice import AdminPanelChoice
    from ..models.admin_panel_rollout import AdminPanelRollout


T = TypeVar("T", bound="AdminPanelCardList")


@_attrs_define
class AdminPanelCardList:
    """Every card, the editor's choice lists, and the rollout figures.

    Attributes:
        data (list[AdminPanelCard]):
        placements (list[AdminPanelChoice]):
        audiences (list[AdminPanelChoice]):
        rollout (AdminPanelRollout): How far the must-use plugin has actually reached, **counted from sites that asked
            us** rather than from what we published.
    """

    data: list[AdminPanelCard]
    placements: list[AdminPanelChoice]
    audiences: list[AdminPanelChoice]
    rollout: AdminPanelRollout

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        placements = []
        for placements_item_data in self.placements:
            placements_item = placements_item_data.to_dict()
            placements.append(placements_item)

        audiences = []
        for audiences_item_data in self.audiences:
            audiences_item = audiences_item_data.to_dict()
            audiences.append(audiences_item)

        rollout = self.rollout.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "placements": placements,
                "audiences": audiences,
                "rollout": rollout,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_panel_card import AdminPanelCard  # noqa: PLC0415
        from ..models.admin_panel_choice import AdminPanelChoice  # noqa: PLC0415
        from ..models.admin_panel_rollout import AdminPanelRollout  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminPanelCard.from_dict(data_item_data)

            data.append(data_item)

        placements = []
        _placements = d.pop("placements")
        for placements_item_data in _placements:
            placements_item = AdminPanelChoice.from_dict(placements_item_data)

            placements.append(placements_item)

        audiences = []
        _audiences = d.pop("audiences")
        for audiences_item_data in _audiences:
            audiences_item = AdminPanelChoice.from_dict(audiences_item_data)

            audiences.append(audiences_item)

        rollout = AdminPanelRollout.from_dict(d.pop("rollout"))

        admin_panel_card_list = cls(
            data=data,
            placements=placements,
            audiences=audiences,
            rollout=rollout,
        )

        return admin_panel_card_list
