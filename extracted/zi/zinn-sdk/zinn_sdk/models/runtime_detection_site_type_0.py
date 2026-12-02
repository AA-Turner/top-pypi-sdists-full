from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RuntimeDetectionSiteType0")


@_attrs_define
class RuntimeDetectionSiteType0:
    """The site we attributed this to. ⛔ `null` is a REAL answer — a host-level detection names no site and is not less
    serious for it. Render it as "host-level", never as missing data.

        Attributes:
            id (UUID):
            primary_domain (str):
            org_id (UUID):
    """

    id: UUID
    primary_domain: str
    org_id: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        primary_domain = self.primary_domain

        org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "primary_domain": primary_domain,
                "org_id": org_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        primary_domain = d.pop("primary_domain")

        org_id = UUID(d.pop("org_id"))

        runtime_detection_site_type_0 = cls(
            id=id,
            primary_domain=primary_domain,
            org_id=org_id,
        )

        runtime_detection_site_type_0.additional_properties = d
        return runtime_detection_site_type_0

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
