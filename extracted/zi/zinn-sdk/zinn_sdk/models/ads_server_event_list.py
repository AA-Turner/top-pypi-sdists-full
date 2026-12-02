from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_server_event import AdsServerEvent
    from ..models.ads_server_event_network import AdsServerEventNetwork


T = TypeVar("T", bound="AdsServerEventList")


@_attrs_define
class AdsServerEventList:
    """
    Attributes:
        data (list[AdsServerEvent]):
        networks (list[AdsServerEventNetwork]):
        waiting (int):
    """

    data: list[AdsServerEvent]
    networks: list[AdsServerEventNetwork]
    waiting: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        networks = []
        for networks_item_data in self.networks:
            networks_item = networks_item_data.to_dict()
            networks.append(networks_item)

        waiting = self.waiting

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "networks": networks,
                "waiting": waiting,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_server_event import AdsServerEvent  # noqa: PLC0415
        from ..models.ads_server_event_network import AdsServerEventNetwork  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsServerEvent.from_dict(data_item_data)

            data.append(data_item)

        networks = []
        _networks = d.pop("networks")
        for networks_item_data in _networks:
            networks_item = AdsServerEventNetwork.from_dict(networks_item_data)

            networks.append(networks_item)

        waiting = d.pop("waiting")

        ads_server_event_list = cls(
            data=data,
            networks=networks,
            waiting=waiting,
        )

        ads_server_event_list.additional_properties = d
        return ads_server_event_list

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
