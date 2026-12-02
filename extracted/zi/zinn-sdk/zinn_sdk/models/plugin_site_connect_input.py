from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginSiteConnectInput")


@_attrs_define
class PluginSiteConnectInput:
    """
    Attributes:
        email (str):
        product (str):  Example: tranzly.
        site_url (str):
        consent (bool): Must be literally `true` — the site owner agreed on the consent screen (WordPress.org Guideline
            7). Anything else is `422`.
        name (str | Unset):
        site_name (str | Unset):
        plugin_version (str | Unset):
        wp_version (str | Unset):
        php_version (str | Unset):
        locale (str | Unset): The WordPress locale (`fr_FR`); mail to the contact is rendered in it.
        website (str | Unset): Honeypot. Must be empty.
    """

    email: str
    product: str
    site_url: str
    consent: bool
    name: str | Unset = UNSET
    site_name: str | Unset = UNSET
    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    php_version: str | Unset = UNSET
    locale: str | Unset = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        product = self.product

        site_url = self.site_url

        consent = self.consent

        name = self.name

        site_name = self.site_name

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        php_version = self.php_version

        locale = self.locale

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "product": product,
                "site_url": site_url,
                "consent": consent,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if site_name is not UNSET:
            field_dict["site_name"] = site_name
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if locale is not UNSET:
            field_dict["locale"] = locale
        if website is not UNSET:
            field_dict["website"] = website

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        product = d.pop("product")

        site_url = d.pop("site_url")

        consent = d.pop("consent")

        name = d.pop("name", UNSET)

        site_name = d.pop("site_name", UNSET)

        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        php_version = d.pop("php_version", UNSET)

        locale = d.pop("locale", UNSET)

        website = d.pop("website", UNSET)

        plugin_site_connect_input = cls(
            email=email,
            product=product,
            site_url=site_url,
            consent=consent,
            name=name,
            site_name=site_name,
            plugin_version=plugin_version,
            wp_version=wp_version,
            php_version=php_version,
            locale=locale,
            website=website,
        )

        plugin_site_connect_input.additional_properties = d
        return plugin_site_connect_input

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
