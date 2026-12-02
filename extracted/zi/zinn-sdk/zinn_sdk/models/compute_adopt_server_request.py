from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeAdoptServerRequest")


@_attrs_define
class ComputeAdoptServerRequest:
    """Take an existing provider machine into an organisation.

    ⛔⛔ **Refused when the platform already holds that machine, in ANY organisation.** The check is across tenants rather
    than within one: a per-organisation check would let the same physical machine be adopted twice, and every control on
    both screens would then operate the other customer's server.

        Attributes:
            org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            deploy_target (str): Which range it is on, as `listUnenrolledComputeServers` reported it.
            vendor_server_id (str): The provider's id for the machine.
            name (str | Unset): What the customer will see it called. Blank takes the provider's name.
            plan_code (str | Unset): The sold plan it should be attributed to, or `""`.
    """

    org_id: UUID
    deploy_target: str
    vendor_server_id: str
    name: str | Unset = UNSET
    plan_code: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        deploy_target = self.deploy_target

        vendor_server_id = self.vendor_server_id

        name = self.name

        plan_code = self.plan_code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "deploy_target": deploy_target,
                "vendor_server_id": vendor_server_id,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        deploy_target = d.pop("deploy_target")

        vendor_server_id = d.pop("vendor_server_id")

        name = d.pop("name", UNSET)

        plan_code = d.pop("plan_code", UNSET)

        compute_adopt_server_request = cls(
            org_id=org_id,
            deploy_target=deploy_target,
            vendor_server_id=vendor_server_id,
            name=name,
            plan_code=plan_code,
        )

        return compute_adopt_server_request
