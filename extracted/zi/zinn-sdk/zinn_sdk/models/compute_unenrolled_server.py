from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeUnenrolledServer")


@_attrs_define
class ComputeUnenrolledServer:
    """One machine that exists at a provider, and whether the platform holds a row for it.

    ⛔ Machines we already hold are **reported, not filtered out**. "There are no new machines" and "the provider
    answered nothing" are the same empty list, and an operator has to be able to tell a healthy account from a broken
    credential.

        Attributes:
            vendor_server_id (str): The **provider's** id, which is what an adoption sends back.
            deploy_target (str): Which range the machine is on.
            name (str): Its name at the provider
            provider (str): The platform it sits on
            spec (str): Its size at the provider
            zone (str): Its location
            status (str): The provider's own state word
            addresses (list[str]): Public addresses, where the provider states them.
            enrolled (bool): Whether the platform already holds a row for this machine.
            enrolled_org_id (str): The organisation that owns it when enrolled, `""` otherwise.
    """

    vendor_server_id: str
    deploy_target: str
    name: str
    provider: str
    spec: str
    zone: str
    status: str
    addresses: list[str]
    enrolled: bool
    enrolled_org_id: str

    def to_dict(self) -> dict[str, Any]:
        vendor_server_id = self.vendor_server_id

        deploy_target = self.deploy_target

        name = self.name

        provider = self.provider

        spec = self.spec

        zone = self.zone

        status = self.status

        addresses = self.addresses

        enrolled = self.enrolled

        enrolled_org_id = self.enrolled_org_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "vendor_server_id": vendor_server_id,
                "deploy_target": deploy_target,
                "name": name,
                "provider": provider,
                "spec": spec,
                "zone": zone,
                "status": status,
                "addresses": addresses,
                "enrolled": enrolled,
                "enrolled_org_id": enrolled_org_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor_server_id = d.pop("vendor_server_id")

        deploy_target = d.pop("deploy_target")

        name = d.pop("name")

        provider = d.pop("provider")

        spec = d.pop("spec")

        zone = d.pop("zone")

        status = d.pop("status")

        addresses = cast(list[str], d.pop("addresses"))

        enrolled = d.pop("enrolled")

        enrolled_org_id = d.pop("enrolled_org_id")

        compute_unenrolled_server = cls(
            vendor_server_id=vendor_server_id,
            deploy_target=deploy_target,
            name=name,
            provider=provider,
            spec=spec,
            zone=zone,
            status=status,
            addresses=addresses,
            enrolled=enrolled,
            enrolled_org_id=enrolled_org_id,
        )

        return compute_unenrolled_server
