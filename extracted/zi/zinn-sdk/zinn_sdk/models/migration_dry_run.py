from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.migration_planned_move import MigrationPlannedMove
    from ..models.migration_worker_load import MigrationWorkerLoad


T = TypeVar("T", bound="MigrationDryRun")


@_attrs_define
class MigrationDryRun:
    """The whole proposed batch, planned but not executed. Every site is listed, including the ones that cannot be placed.

    Attributes:
        moves (list[MigrationPlannedMove]):
        placeable (int):
        blocked (int):
        resulting_load (list[MigrationWorkerLoad]):
    """

    moves: list[MigrationPlannedMove]
    placeable: int
    blocked: int
    resulting_load: list[MigrationWorkerLoad]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        placeable = self.placeable

        blocked = self.blocked

        resulting_load = []
        for resulting_load_item_data in self.resulting_load:
            resulting_load_item = resulting_load_item_data.to_dict()
            resulting_load.append(resulting_load_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "moves": moves,
                "placeable": placeable,
                "blocked": blocked,
                "resulting_load": resulting_load,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_planned_move import MigrationPlannedMove  # noqa: PLC0415
        from ..models.migration_worker_load import MigrationWorkerLoad  # noqa: PLC0415

        d = dict(src_dict)
        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = MigrationPlannedMove.from_dict(moves_item_data)

            moves.append(moves_item)

        placeable = d.pop("placeable")

        blocked = d.pop("blocked")

        resulting_load = []
        _resulting_load = d.pop("resulting_load")
        for resulting_load_item_data in _resulting_load:
            resulting_load_item = MigrationWorkerLoad.from_dict(resulting_load_item_data)

            resulting_load.append(resulting_load_item)

        migration_dry_run = cls(
            moves=moves,
            placeable=placeable,
            blocked=blocked,
            resulting_load=resulting_load,
        )

        migration_dry_run.additional_properties = d
        return migration_dry_run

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
