from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.list_connected_servers_response_200_offered_modes_item import (
    ListConnectedServersResponse200OfferedModesItem,
)
from ..models.list_connected_servers_response_200_offered_os_item import ListConnectedServersResponse200OfferedOsItem

if TYPE_CHECKING:
    from ..models.connected_server import ConnectedServer
    from ..models.connected_server_quote import ConnectedServerQuote


T = TypeVar("T", bound="ListConnectedServersResponse200")


@_attrs_define
class ListConnectedServersResponse200:
    """
    Attributes:
        data (list[ConnectedServer]):
        next_ (ConnectedServerQuote):
        offered_os (list[ListConnectedServersResponse200OfferedOsItem]):
        offered_modes (list[ListConnectedServersResponse200OfferedModesItem]):
        panel_consent_version (str):
    """

    data: list[ConnectedServer]
    next_: ConnectedServerQuote
    offered_os: list[ListConnectedServersResponse200OfferedOsItem]
    offered_modes: list[ListConnectedServersResponse200OfferedModesItem]
    panel_consent_version: str

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        next_ = self.next_.to_dict()

        offered_os = []
        for offered_os_item_data in self.offered_os:
            offered_os_item = offered_os_item_data.value
            offered_os.append(offered_os_item)

        offered_modes = []
        for offered_modes_item_data in self.offered_modes:
            offered_modes_item = offered_modes_item_data.value
            offered_modes.append(offered_modes_item)

        panel_consent_version = self.panel_consent_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "next": next_,
                "offered_os": offered_os,
                "offered_modes": offered_modes,
                "panel_consent_version": panel_consent_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server import ConnectedServer  # noqa: PLC0415
        from ..models.connected_server_quote import ConnectedServerQuote  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ConnectedServer.from_dict(data_item_data)

            data.append(data_item)

        next_ = ConnectedServerQuote.from_dict(d.pop("next"))

        offered_os = []
        _offered_os = d.pop("offered_os")
        for offered_os_item_data in _offered_os:
            offered_os_item = ListConnectedServersResponse200OfferedOsItem(offered_os_item_data)

            offered_os.append(offered_os_item)

        offered_modes = []
        _offered_modes = d.pop("offered_modes")
        for offered_modes_item_data in _offered_modes:
            offered_modes_item = ListConnectedServersResponse200OfferedModesItem(offered_modes_item_data)

            offered_modes.append(offered_modes_item)

        panel_consent_version = d.pop("panel_consent_version")

        list_connected_servers_response_200 = cls(
            data=data,
            next_=next_,
            offered_os=offered_os,
            offered_modes=offered_modes,
            panel_consent_version=panel_consent_version,
        )

        return list_connected_servers_response_200
