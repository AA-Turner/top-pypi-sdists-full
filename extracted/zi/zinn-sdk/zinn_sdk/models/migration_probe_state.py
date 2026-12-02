from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_probe_state_status import MigrationProbeStateStatus

if TYPE_CHECKING:
    from ..models.migration_source_inventory import MigrationSourceInventory


T = TypeVar("T", bound="MigrationProbeState")


@_attrs_define
class MigrationProbeState:
    """One credentialed migration probe. `inventory` is set only when `status` is `done`; a refused probe is answered as a
    422 instead of this body.

        Attributes:
            probe_id (UUID):
            status (MigrationProbeStateStatus):
            inventory (MigrationSourceInventory | None):
    """

    probe_id: UUID
    status: MigrationProbeStateStatus
    inventory: MigrationSourceInventory | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.migration_source_inventory import MigrationSourceInventory  # noqa: PLC0415

        probe_id = str(self.probe_id)

        status = self.status.value

        inventory: dict[str, Any] | None
        if isinstance(self.inventory, MigrationSourceInventory):
            inventory = self.inventory.to_dict()
        else:
            inventory = self.inventory

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "probe_id": probe_id,
                "status": status,
                "inventory": inventory,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_source_inventory import MigrationSourceInventory  # noqa: PLC0415

        d = dict(src_dict)
        probe_id = UUID(d.pop("probe_id"))

        status = MigrationProbeStateStatus(d.pop("status"))

        def _parse_inventory(data: object) -> MigrationSourceInventory | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                inventory_type_1 = MigrationSourceInventory.from_dict(data)

                return inventory_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MigrationSourceInventory | None, data)

        inventory = _parse_inventory(d.pop("inventory"))

        migration_probe_state = cls(
            probe_id=probe_id,
            status=status,
            inventory=inventory,
        )

        migration_probe_state.additional_properties = d
        return migration_probe_state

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
