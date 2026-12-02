from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerService")


@_attrs_define
class ComputeServerService:
    """One service unit running inside a machine.

    Attributes:
        name (str): The provider's human description, e.g. `Apache HTTP Service`.
        unit (str): The unit's own name, e.g. `httpd.service`.
        state (str): Whether the unit is active at all, e.g. `active` or `inactive`. This is the field to judge "is it
            meant to be running"; `status` is the finer detail underneath it.
        status (str): The finer sub-state, e.g. `running`, `dead`, `exited`. Deliberately a separate field from `state`
            and not folded into it: a unit can be `active` and yet not `running`, and collapsing the two reports a stopped
            service as healthy.
        loaded (bool): Whether the provider could load the unit's definition at all. `false` means the unit file is
            missing, masked or broken - a different fault from "stopped", and one a restart will not fix.
    """

    name: str
    unit: str
    state: str
    status: str
    loaded: bool

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        unit = self.unit

        state = self.state

        status = self.status

        loaded = self.loaded

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "unit": unit,
                "state": state,
                "status": status,
                "loaded": loaded,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        unit = d.pop("unit")

        state = d.pop("state")

        status = d.pop("status")

        loaded = d.pop("loaded")

        compute_server_service = cls(
            name=name,
            unit=unit,
            state=state,
            status=status,
            loaded=loaded,
        )

        return compute_server_service
