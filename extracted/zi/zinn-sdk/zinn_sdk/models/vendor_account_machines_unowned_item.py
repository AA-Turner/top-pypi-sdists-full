from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.vendor_account_machines_unowned_item_reason import VendorAccountMachinesUnownedItemReason

T = TypeVar("T", bound="VendorAccountMachinesUnownedItem")


@_attrs_define
class VendorAccountMachinesUnownedItem:
    """
    Attributes:
        vendor_id (str):
        name (str):
        zone (str):
        spec (str):
        reason (VendorAccountMachinesUnownedItemReason):
        server_id (str): Our server row id; empty when there is no record.
        server_label (str): Our server row's label (DAY-0881); empty when there is no record or no label.
        org_id (str): The row's org; empty when there is no record.
        org_name (str): The row's org by name (DAY-0881); empty when there is no record or the org is gone.
    """

    vendor_id: str
    name: str
    zone: str
    spec: str
    reason: VendorAccountMachinesUnownedItemReason
    server_id: str
    server_label: str
    org_id: str
    org_name: str

    def to_dict(self) -> dict[str, Any]:
        vendor_id = self.vendor_id

        name = self.name

        zone = self.zone

        spec = self.spec

        reason = self.reason.value

        server_id = self.server_id

        server_label = self.server_label

        org_id = self.org_id

        org_name = self.org_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "vendor_id": vendor_id,
                "name": name,
                "zone": zone,
                "spec": spec,
                "reason": reason,
                "server_id": server_id,
                "server_label": server_label,
                "org_id": org_id,
                "org_name": org_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor_id = d.pop("vendor_id")

        name = d.pop("name")

        zone = d.pop("zone")

        spec = d.pop("spec")

        reason = VendorAccountMachinesUnownedItemReason(d.pop("reason"))

        server_id = d.pop("server_id")

        server_label = d.pop("server_label")

        org_id = d.pop("org_id")

        org_name = d.pop("org_name")

        vendor_account_machines_unowned_item = cls(
            vendor_id=vendor_id,
            name=name,
            zone=zone,
            spec=spec,
            reason=reason,
            server_id=server_id,
            server_label=server_label,
            org_id=org_id,
            org_name=org_name,
        )

        return vendor_account_machines_unowned_item
