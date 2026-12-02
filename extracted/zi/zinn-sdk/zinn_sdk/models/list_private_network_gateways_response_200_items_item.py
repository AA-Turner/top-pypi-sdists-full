from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_private_network_gateways_response_200_items_item_health import (
    ListPrivateNetworkGatewaysResponse200ItemsItemHealth,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="ListPrivateNetworkGatewaysResponse200ItemsItem")


@_attrs_define
class ListPrivateNetworkGatewaysResponse200ItemsItem:
    """
    Attributes:
        code (str):
        region_label (str):
        status (str):
        health (ListPrivateNetworkGatewaysResponse200ItemsItemHealth):
        endpoint_host (str | Unset):
        endpoint_port (int | Unset):
        client_subnet (str | Unset):
        routed_destinations (list[str] | Unset):
        public_key (str | Unset): The gateway's PUBLIC key. It is in every client config by design and is not a secret;
            no private key exists in this system to leak.
        orgs (int | Unset):
        active_devices (int | Unset):
        revoked_devices (int | Unset):
        last_sync_attempted_at (datetime.datetime | None | Unset):
        last_synced_at (datetime.datetime | None | Unset):
        last_sync_error (str | Unset):
    """

    code: str
    region_label: str
    status: str
    health: ListPrivateNetworkGatewaysResponse200ItemsItemHealth
    endpoint_host: str | Unset = UNSET
    endpoint_port: int | Unset = UNSET
    client_subnet: str | Unset = UNSET
    routed_destinations: list[str] | Unset = UNSET
    public_key: str | Unset = UNSET
    orgs: int | Unset = UNSET
    active_devices: int | Unset = UNSET
    revoked_devices: int | Unset = UNSET
    last_sync_attempted_at: datetime.datetime | None | Unset = UNSET
    last_synced_at: datetime.datetime | None | Unset = UNSET
    last_sync_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        region_label = self.region_label

        status = self.status

        health = self.health.value

        endpoint_host = self.endpoint_host

        endpoint_port = self.endpoint_port

        client_subnet = self.client_subnet

        routed_destinations: list[str] | Unset = UNSET
        if not isinstance(self.routed_destinations, Unset):
            routed_destinations = self.routed_destinations

        public_key = self.public_key

        orgs = self.orgs

        active_devices = self.active_devices

        revoked_devices = self.revoked_devices

        last_sync_attempted_at: None | str | Unset
        if isinstance(self.last_sync_attempted_at, Unset):
            last_sync_attempted_at = UNSET
        elif isinstance(self.last_sync_attempted_at, datetime.datetime):
            last_sync_attempted_at = self.last_sync_attempted_at.isoformat()
        else:
            last_sync_attempted_at = self.last_sync_attempted_at

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_sync_error = self.last_sync_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "region_label": region_label,
                "status": status,
                "health": health,
            }
        )
        if endpoint_host is not UNSET:
            field_dict["endpoint_host"] = endpoint_host
        if endpoint_port is not UNSET:
            field_dict["endpoint_port"] = endpoint_port
        if client_subnet is not UNSET:
            field_dict["client_subnet"] = client_subnet
        if routed_destinations is not UNSET:
            field_dict["routed_destinations"] = routed_destinations
        if public_key is not UNSET:
            field_dict["public_key"] = public_key
        if orgs is not UNSET:
            field_dict["orgs"] = orgs
        if active_devices is not UNSET:
            field_dict["active_devices"] = active_devices
        if revoked_devices is not UNSET:
            field_dict["revoked_devices"] = revoked_devices
        if last_sync_attempted_at is not UNSET:
            field_dict["last_sync_attempted_at"] = last_sync_attempted_at
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if last_sync_error is not UNSET:
            field_dict["last_sync_error"] = last_sync_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        region_label = d.pop("region_label")

        status = d.pop("status")

        health = ListPrivateNetworkGatewaysResponse200ItemsItemHealth(d.pop("health"))

        endpoint_host = d.pop("endpoint_host", UNSET)

        endpoint_port = d.pop("endpoint_port", UNSET)

        client_subnet = d.pop("client_subnet", UNSET)

        routed_destinations = cast(list[str], d.pop("routed_destinations", UNSET))

        public_key = d.pop("public_key", UNSET)

        orgs = d.pop("orgs", UNSET)

        active_devices = d.pop("active_devices", UNSET)

        revoked_devices = d.pop("revoked_devices", UNSET)

        def _parse_last_sync_attempted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sync_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_sync_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_sync_attempted_at = _parse_last_sync_attempted_at(d.pop("last_sync_attempted_at", UNSET))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at", UNSET))

        last_sync_error = d.pop("last_sync_error", UNSET)

        list_private_network_gateways_response_200_items_item = cls(
            code=code,
            region_label=region_label,
            status=status,
            health=health,
            endpoint_host=endpoint_host,
            endpoint_port=endpoint_port,
            client_subnet=client_subnet,
            routed_destinations=routed_destinations,
            public_key=public_key,
            orgs=orgs,
            active_devices=active_devices,
            revoked_devices=revoked_devices,
            last_sync_attempted_at=last_sync_attempted_at,
            last_synced_at=last_synced_at,
            last_sync_error=last_sync_error,
        )

        list_private_network_gateways_response_200_items_item.additional_properties = d
        return list_private_network_gateways_response_200_items_item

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
