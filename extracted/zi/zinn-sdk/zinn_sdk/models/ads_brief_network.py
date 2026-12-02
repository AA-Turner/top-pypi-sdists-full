from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_network_state import AdsBriefNetworkState

if TYPE_CHECKING:
    from ..models.ads_brief_network_connections_item import AdsBriefNetworkConnectionsItem


T = TypeVar("T", bound="AdsBriefNetwork")


@_attrs_define
class AdsBriefNetwork:
    """
    Attributes:
        network (str):
        label (str):
        state (AdsBriefNetworkState):
        connections (list[AdsBriefNetworkConnectionsItem]):
    """

    network: str
    label: str
    state: AdsBriefNetworkState
    connections: list[AdsBriefNetworkConnectionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        label = self.label

        state = self.state.value

        connections = []
        for connections_item_data in self.connections:
            connections_item = connections_item_data.to_dict()
            connections.append(connections_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
                "label": label,
                "state": state,
                "connections": connections,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brief_network_connections_item import AdsBriefNetworkConnectionsItem  # noqa: PLC0415

        d = dict(src_dict)
        network = d.pop("network")

        label = d.pop("label")

        state = AdsBriefNetworkState(d.pop("state"))

        connections = []
        _connections = d.pop("connections")
        for connections_item_data in _connections:
            connections_item = AdsBriefNetworkConnectionsItem.from_dict(connections_item_data)

            connections.append(connections_item)

        ads_brief_network = cls(
            network=network,
            label=label,
            state=state,
            connections=connections,
        )

        ads_brief_network.additional_properties = d
        return ads_brief_network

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
