from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_host_estate import ManagedHostEstate
from ..models.managed_host_restore_point import ManagedHostRestorePoint

T = TypeVar("T", bound="ManagedHost")


@_attrs_define
class ManagedHost:
    """One box the update agent is responsible for keeping current.

    Attributes:
        id (UUID):
        name (str): The k8s node name, the worker hostname, or the CI host name.
        estate (ManagedHostEstate):
        role (str): `control-plane` / `agent` / `ci` / a Deployment name. A label for a human reading the fleet screen,
            never something code branches on.
        provider (str): `hcloud` / `robot` / `k8s`. Decides which restore points are even POSSIBLE — Hetzner Robot
            (dedicated) has no snapshot API and hcloud does.
        worker_id (None | UUID): The `hosting.Worker` this host serves as, for a worker box; null for every other
            estate. A soft link, not a foreign key, so a host row outlives a worker rebuild.
        restore_point (ManagedHostRestorePoint):
        can_roll_back (bool): False means this host is **refused for upgrades** until something establishes it has a way
            back. A deliberate safe state, not an error — but an operator who cannot see it will read "no upgrades applied"
            as the agent working.
        inventoried_at (datetime.datetime | None): When the sweep last REACHED this host — stamped before its result is
            read, so a box we cannot read still advances the queue instead of pinning its head for ever. Null means never
            inventoried, which must never render as "0 components, healthy".
        inventory_ok_at (datetime.datetime | None): When an inventory last SUCCEEDED. A second column deliberately: one
            cannot both order the queue and feed the staleness alarm.
        components (int): How many components are inventoried on this host.
        behind (int): How many of them the box's own repositories offer something other than what is installed.
            Components whose availability is UNKNOWN are excluded, so "we could not read the repos" never counts as "an
            update is waiting".
        retired_at (datetime.datetime | None):
    """

    id: UUID
    name: str
    estate: ManagedHostEstate
    role: str
    provider: str
    worker_id: None | UUID
    restore_point: ManagedHostRestorePoint
    can_roll_back: bool
    inventoried_at: datetime.datetime | None
    inventory_ok_at: datetime.datetime | None
    components: int
    behind: int
    retired_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        estate = self.estate.value

        role = self.role

        provider = self.provider

        worker_id: None | str
        if isinstance(self.worker_id, UUID):
            worker_id = str(self.worker_id)
        else:
            worker_id = self.worker_id

        restore_point = self.restore_point.value

        can_roll_back = self.can_roll_back

        inventoried_at: None | str
        if isinstance(self.inventoried_at, datetime.datetime):
            inventoried_at = self.inventoried_at.isoformat()
        else:
            inventoried_at = self.inventoried_at

        inventory_ok_at: None | str
        if isinstance(self.inventory_ok_at, datetime.datetime):
            inventory_ok_at = self.inventory_ok_at.isoformat()
        else:
            inventory_ok_at = self.inventory_ok_at

        components = self.components

        behind = self.behind

        retired_at: None | str
        if isinstance(self.retired_at, datetime.datetime):
            retired_at = self.retired_at.isoformat()
        else:
            retired_at = self.retired_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "estate": estate,
                "role": role,
                "provider": provider,
                "worker_id": worker_id,
                "restore_point": restore_point,
                "can_roll_back": can_roll_back,
                "inventoried_at": inventoried_at,
                "inventory_ok_at": inventory_ok_at,
                "components": components,
                "behind": behind,
                "retired_at": retired_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        estate = ManagedHostEstate(d.pop("estate"))

        role = d.pop("role")

        provider = d.pop("provider")

        def _parse_worker_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                worker_id_type_0 = UUID(data)

                return worker_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        worker_id = _parse_worker_id(d.pop("worker_id"))

        restore_point = ManagedHostRestorePoint(d.pop("restore_point"))

        can_roll_back = d.pop("can_roll_back")

        def _parse_inventoried_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                inventoried_at_type_0 = datetime.datetime.fromisoformat(data)

                return inventoried_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        inventoried_at = _parse_inventoried_at(d.pop("inventoried_at"))

        def _parse_inventory_ok_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                inventory_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return inventory_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        inventory_ok_at = _parse_inventory_ok_at(d.pop("inventory_ok_at"))

        components = d.pop("components")

        behind = d.pop("behind")

        def _parse_retired_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retired_at_type_0 = datetime.datetime.fromisoformat(data)

                return retired_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        retired_at = _parse_retired_at(d.pop("retired_at"))

        managed_host = cls(
            id=id,
            name=name,
            estate=estate,
            role=role,
            provider=provider,
            worker_id=worker_id,
            restore_point=restore_point,
            can_roll_back=can_roll_back,
            inventoried_at=inventoried_at,
            inventory_ok_at=inventory_ok_at,
            components=components,
            behind=behind,
            retired_at=retired_at,
        )

        managed_host.additional_properties = d
        return managed_host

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
