from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.fleet_panel_credential import FleetPanelCredential


T = TypeVar("T", bound="FleetPanelCredentials")


@_attrs_define
class FleetPanelCredentials:
    """Every panel on one server (staff, audit-logged).

    Attributes:
        hostname (str):
        panels (list[FleetPanelCredential]):
    """

    hostname: str
    panels: list[FleetPanelCredential]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        panels = []
        for panels_item_data in self.panels:
            panels_item = panels_item_data.to_dict()
            panels.append(panels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "panels": panels,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_panel_credential import FleetPanelCredential  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        panels = []
        _panels = d.pop("panels")
        for panels_item_data in _panels:
            panels_item = FleetPanelCredential.from_dict(panels_item_data)

            panels.append(panels_item)

        fleet_panel_credentials = cls(
            hostname=hostname,
            panels=panels,
        )

        fleet_panel_credentials.additional_properties = d
        return fleet_panel_credentials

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
