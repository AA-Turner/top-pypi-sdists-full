from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectExternalSiteBody")


@_attrs_define
class ConnectExternalSiteBody:
    """
    Attributes:
        url (str): The site's address, e.g. `https://example.com` or `https://example.com/blog`.
        username (str):
        application_password (str): The application password WordPress generated. Spaces are ignored, so it may be
            pasted exactly as displayed.
        name (str | Unset):
    """

    url: str
    username: str
    application_password: str
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        username = self.username

        application_password = self.application_password

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "username": username,
                "application_password": application_password,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        username = d.pop("username")

        application_password = d.pop("application_password")

        name = d.pop("name", UNSET)

        connect_external_site_body = cls(
            url=url,
            username=username,
            application_password=application_password,
            name=name,
        )

        connect_external_site_body.additional_properties = d
        return connect_external_site_body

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
