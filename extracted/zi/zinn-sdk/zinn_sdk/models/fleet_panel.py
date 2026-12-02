from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_component_status import FleetComponentStatus
from ..models.fleet_panel_kind import FleetPanelKind

T = TypeVar("T", bound="FleetPanel")


@_attrs_define
class FleetPanel:
    """One ops panel on a host. The URL is deliberately absent — it is minted on click by `mintFleetPanelLink` so a list
    render never publishes every box's panel address.

        Attributes:
            kind (FleetPanelKind): The ops panels a fleet host exposes behind Cloudflare Access.
            status (FleetComponentStatus): Per-component health. `unknown` is a first-class value — a component the host has
                not reported recently is never shown as `ok`.
            vault_pointer (str): Vault path to the panel's admin credential — a pointer, never the secret. Empty when the
                host has not reported one.
    """

    kind: FleetPanelKind
    status: FleetComponentStatus
    vault_pointer: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        status = self.status.value

        vault_pointer = self.vault_pointer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
                "vault_pointer": vault_pointer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = FleetPanelKind(d.pop("kind"))

        status = FleetComponentStatus(d.pop("status"))

        vault_pointer = d.pop("vault_pointer")

        fleet_panel = cls(
            kind=kind,
            status=status,
            vault_pointer=vault_pointer,
        )

        fleet_panel.additional_properties = d
        return fleet_panel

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
