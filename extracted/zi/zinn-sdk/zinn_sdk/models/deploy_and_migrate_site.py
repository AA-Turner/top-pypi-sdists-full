from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DeployAndMigrateSite")


@_attrs_define
class DeployAndMigrateSite:
    """The site to create. ⛔ **Nested rather than flattened**, and the nesting is load-bearing: `MigrationCredentials`
    already has a `host` (the server we are migrating *from*) and this needs `primary_domain` (the address we are
    migrating *to*). Side by side in one body, a customer — and a future reader — reads them as the same thing. Every
    field is forwarded verbatim to the same validation `POST /v1/sites` uses.

        Attributes:
            primary_domain (str):
            product_line (str):
            stack_type (str): ⛔ **Required.** `POST /v1/sites` refuses a create with no `stack_type` when no blueprint is
                named, so an optional field here is a `422` for every caller. It is deliberately not defaulted server-side: the
                migration applies the source's files and database onto whatever stack the site was created with, so guessing
                WordPress for a plain PHP site lands the estate on the wrong runtime with no error anywhere.
            plan_id (str | Unset):
            name (str | Unset):
            region (str | Unset):
            org_id (str | Unset):
    """

    primary_domain: str
    product_line: str
    stack_type: str
    plan_id: str | Unset = UNSET
    name: str | Unset = UNSET
    region: str | Unset = UNSET
    org_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        primary_domain = self.primary_domain

        product_line = self.product_line

        stack_type = self.stack_type

        plan_id = self.plan_id

        name = self.name

        region = self.region

        org_id = self.org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "primary_domain": primary_domain,
                "product_line": product_line,
                "stack_type": stack_type,
            }
        )
        if plan_id is not UNSET:
            field_dict["plan_id"] = plan_id
        if name is not UNSET:
            field_dict["name"] = name
        if region is not UNSET:
            field_dict["region"] = region
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_domain = d.pop("primary_domain")

        product_line = d.pop("product_line")

        stack_type = d.pop("stack_type")

        plan_id = d.pop("plan_id", UNSET)

        name = d.pop("name", UNSET)

        region = d.pop("region", UNSET)

        org_id = d.pop("org_id", UNSET)

        deploy_and_migrate_site = cls(
            primary_domain=primary_domain,
            product_line=product_line,
            stack_type=stack_type,
            plan_id=plan_id,
            name=name,
            region=region,
            org_id=org_id,
        )

        deploy_and_migrate_site.additional_properties = d
        return deploy_and_migrate_site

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
