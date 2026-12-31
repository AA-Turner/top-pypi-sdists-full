from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WordPressComponentSite")


@_attrs_define
class WordPressComponentSite:
    """One site that has the plugin or theme.

    Attributes:
        site_id (UUID):
        name (str): The site's own name; empty when it has none.
        primary_domain (str):
        status (str): `active`, `active-network` or `inactive`.
        version (str): Empty when the site did not say.
        update_version (str): The waiting version; empty when current.
    """

    site_id: UUID
    name: str
    primary_domain: str
    status: str
    version: str
    update_version: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        name = self.name

        primary_domain = self.primary_domain

        status = self.status

        version = self.version

        update_version = self.update_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "name": name,
                "primary_domain": primary_domain,
                "status": status,
                "version": version,
                "update_version": update_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        name = d.pop("name")

        primary_domain = d.pop("primary_domain")

        status = d.pop("status")

        version = d.pop("version")

        update_version = d.pop("update_version")

        word_press_component_site = cls(
            site_id=site_id,
            name=name,
            primary_domain=primary_domain,
            status=status,
            version=version,
            update_version=update_version,
        )

        word_press_component_site.additional_properties = d
        return word_press_component_site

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
