from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ClaimAdsWordPressSiteBody")


@_attrs_define
class ClaimAdsWordPressSiteBody:
    """
    Attributes:
        code (str):
        site_url (str): The site's home_url().
        plugin_version (str | Unset):
        wp_version (str | Unset):
        cloudflare (bool | Unset): A CF-Ray header reached PHP.
    """

    code: str
    site_url: str
    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    cloudflare: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        site_url = self.site_url

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        cloudflare = self.cloudflare

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "site_url": site_url,
            }
        )
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if cloudflare is not UNSET:
            field_dict["cloudflare"] = cloudflare

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        site_url = d.pop("site_url")

        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        cloudflare = d.pop("cloudflare", UNSET)

        claim_ads_word_press_site_body = cls(
            code=code,
            site_url=site_url,
            plugin_version=plugin_version,
            wp_version=wp_version,
            cloudflare=cloudflare,
        )

        claim_ads_word_press_site_body.additional_properties = d
        return claim_ads_word_press_site_body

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
