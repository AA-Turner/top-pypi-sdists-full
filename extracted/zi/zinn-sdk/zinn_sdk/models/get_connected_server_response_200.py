from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server import ConnectedServer


T = TypeVar("T", bound="GetConnectedServerResponse200")


@_attrs_define
class GetConnectedServerResponse200:
    """
    Attributes:
        data (ConnectedServer): A server the customer runs elsewhere, linked by the connect agent (PANEL-L2).
    """

    data: ConnectedServer

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server import ConnectedServer  # noqa: PLC0415

        d = dict(src_dict)
        data = ConnectedServer.from_dict(d.pop("data"))

        get_connected_server_response_200 = cls(
            data=data,
        )

        return get_connected_server_response_200
