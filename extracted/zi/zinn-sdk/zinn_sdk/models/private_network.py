from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.private_network_status import PrivateNetworkStatus

if TYPE_CHECKING:
    from ..models.private_network_device import PrivateNetworkDevice


T = TypeVar("T", bound="PrivateNetwork")


@_attrs_define
class PrivateNetwork:
    """
    Attributes:
        id (UUID):
        region (str): Machine code for the gateway's region, e.g. `eu-nbg1`.
        region_label (str): What the customer sees, e.g. `Germany (Nuremberg)`.
        egress_ip (None | str): The dedicated address every device on this network connects out from — the one to add to
            SSH/SFTP allow-lists. It belongs to this organisation alone; a shared gateway address would mean another
            customer's packets also satisfied those allow-lists.

            Null only in the short window between purchase and the address being attached. While it is null no configuration
            can be issued, so a customer is never handed one that egresses from an address they were told was theirs.
        status (PrivateNetworkStatus): `suspended` means the organisation is not currently in good standing, so devices
            are withheld from the gateway. ⛔ Nothing is deleted — devices resume on their own when payment resumes.
        seats_used (int): Devices currently enrolled and not revoked.
        can_add_device (bool): Whether another device may be enrolled right now. False when the allowance is spent, the
            address has not landed, or the organisation is not in good standing. The screen renders the control as ABSENT
            rather than disabled when this is false.
        items (list[PrivateNetworkDevice]):
    """

    id: UUID
    region: str
    region_label: str
    egress_ip: None | str
    status: PrivateNetworkStatus
    seats_used: int
    can_add_device: bool
    items: list[PrivateNetworkDevice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        region = self.region

        region_label = self.region_label

        egress_ip: None | str
        egress_ip = self.egress_ip

        status = self.status.value

        seats_used = self.seats_used

        can_add_device = self.can_add_device

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "region": region,
                "region_label": region_label,
                "egress_ip": egress_ip,
                "status": status,
                "seats_used": seats_used,
                "can_add_device": can_add_device,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.private_network_device import PrivateNetworkDevice  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        region = d.pop("region")

        region_label = d.pop("region_label")

        def _parse_egress_ip(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        egress_ip = _parse_egress_ip(d.pop("egress_ip"))

        status = PrivateNetworkStatus(d.pop("status"))

        seats_used = d.pop("seats_used")

        can_add_device = d.pop("can_add_device")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PrivateNetworkDevice.from_dict(items_item_data)

            items.append(items_item)

        private_network = cls(
            id=id,
            region=region,
            region_label=region_label,
            egress_ip=egress_ip,
            status=status,
            seats_used=seats_used,
            can_add_device=can_add_device,
            items=items,
        )

        private_network.additional_properties = d
        return private_network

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
