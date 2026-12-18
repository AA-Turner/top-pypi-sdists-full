from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ConnectionDependantSite")


@_attrs_define
class ConnectionDependantSite:
    """
    Attributes:
        site_id (UUID):
        name (str): The site's name, or its domain when unnamed.
        domain (str):
        footprint_free (bool): A footprint-free site always has a CDN, so it blocks a CDN disconnect.
    """

    site_id: UUID
    name: str
    domain: str
    footprint_free: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        name = self.name

        domain = self.domain

        footprint_free = self.footprint_free

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "name": name,
                "domain": domain,
                "footprint_free": footprint_free,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        name = d.pop("name")

        domain = d.pop("domain")

        footprint_free = d.pop("footprint_free")

        connection_dependant_site = cls(
            site_id=site_id,
            name=name,
            domain=domain,
            footprint_free=footprint_free,
        )

        connection_dependant_site.additional_properties = d
        return connection_dependant_site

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
