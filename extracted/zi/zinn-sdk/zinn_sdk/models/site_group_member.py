from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteGroupMember")


@_attrs_define
class SiteGroupMember:
    """
    Attributes:
        id (UUID):
        primary_domain (str):
        name (str):
        status (str):
        product_line (str):
    """

    id: UUID
    primary_domain: str
    name: str
    status: str
    product_line: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        primary_domain = self.primary_domain

        name = self.name

        status = self.status

        product_line = self.product_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "primary_domain": primary_domain,
                "name": name,
                "status": status,
                "product_line": product_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        primary_domain = d.pop("primary_domain")

        name = d.pop("name")

        status = d.pop("status")

        product_line = d.pop("product_line")

        site_group_member = cls(
            id=id,
            primary_domain=primary_domain,
            name=name,
            status=status,
            product_line=product_line,
        )

        site_group_member.additional_properties = d
        return site_group_member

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
