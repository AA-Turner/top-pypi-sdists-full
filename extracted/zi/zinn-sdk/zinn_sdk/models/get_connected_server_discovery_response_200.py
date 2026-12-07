from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server_discovery import ConnectedServerDiscovery


T = TypeVar("T", bound="GetConnectedServerDiscoveryResponse200")


@_attrs_define
class GetConnectedServerDiscoveryResponse200:
    """
    Attributes:
        data (ConnectedServerDiscovery): ANS-049 used-server pre-flight: what was found on the machine, which sites are
            already in the dashboard, and what an import changes (only a dashboard row) and keeps (the web server config,
            files, DNS and any other panel).
    """

    data: ConnectedServerDiscovery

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
        from ..models.connected_server_discovery import ConnectedServerDiscovery  # noqa: PLC0415

        d = dict(src_dict)
        data = ConnectedServerDiscovery.from_dict(d.pop("data"))

        get_connected_server_discovery_response_200 = cls(
            data=data,
        )

        return get_connected_server_discovery_response_200
