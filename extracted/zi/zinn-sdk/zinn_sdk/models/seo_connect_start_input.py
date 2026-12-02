from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoConnectStartInput")


@_attrs_define
class SeoConnectStartInput:
    """
    Attributes:
        site_url (str):
        site_uuid (str): The plugin's own install id, kept in an option; a reconnect replaces the old token.
        consent (bool): Literally `true` — the site owner agreed on the plugin's opt-in screen.
        plugin_version (str | Unset):
        wp_version (str | Unset):
        locale (str | Unset): The WordPress locale (`fr_FR`).
    """

    site_url: str
    site_uuid: str
    consent: bool
    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_url = self.site_url

        site_uuid = self.site_uuid

        consent = self.consent

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_url": site_url,
                "site_uuid": site_uuid,
                "consent": consent,
            }
        )
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_url = d.pop("site_url")

        site_uuid = d.pop("site_uuid")

        consent = d.pop("consent")

        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        locale = d.pop("locale", UNSET)

        seo_connect_start_input = cls(
            site_url=site_url,
            site_uuid=site_uuid,
            consent=consent,
            plugin_version=plugin_version,
            wp_version=wp_version,
            locale=locale,
        )

        seo_connect_start_input.additional_properties = d
        return seo_connect_start_input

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
