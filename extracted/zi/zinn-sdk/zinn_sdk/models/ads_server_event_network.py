from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_server_event_network_platform import AdsServerEventNetworkPlatform
from ..models.ads_server_event_network_status import AdsServerEventNetworkStatus

T = TypeVar("T", bound="AdsServerEventNetwork")


@_attrs_define
class AdsServerEventNetwork:
    """
    Attributes:
        connection_id (UUID):
        platform (AdsServerEventNetworkPlatform):
        external_id (str):
        label (str):
        status (AdsServerEventNetworkStatus):
    """

    connection_id: UUID
    platform: AdsServerEventNetworkPlatform
    external_id: str
    label: str
    status: AdsServerEventNetworkStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform.value

        external_id = self.external_id

        label = self.label

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "external_id": external_id,
                "label": label,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = AdsServerEventNetworkPlatform(d.pop("platform"))

        external_id = d.pop("external_id")

        label = d.pop("label")

        status = AdsServerEventNetworkStatus(d.pop("status"))

        ads_server_event_network = cls(
            connection_id=connection_id,
            platform=platform,
            external_id=external_id,
            label=label,
            status=status,
        )

        ads_server_event_network.additional_properties = d
        return ads_server_event_network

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
