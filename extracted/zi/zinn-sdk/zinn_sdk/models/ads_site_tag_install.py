from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsSiteTagInstall")


@_attrs_define
class AdsSiteTagInstall:
    """
    Attributes:
        script_url (str):
        snippet_html (str): The two lines to paste into every page's head.
        conversion_example (str):
        shopify_pixel (str): Code for Shopify admin → Settings → Customer events → Add custom pixel.
        gtm_container_path (str):
        data_layer_example (str):
    """

    script_url: str
    snippet_html: str
    conversion_example: str
    shopify_pixel: str
    gtm_container_path: str
    data_layer_example: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        script_url = self.script_url

        snippet_html = self.snippet_html

        conversion_example = self.conversion_example

        shopify_pixel = self.shopify_pixel

        gtm_container_path = self.gtm_container_path

        data_layer_example = self.data_layer_example

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "script_url": script_url,
                "snippet_html": snippet_html,
                "conversion_example": conversion_example,
                "shopify_pixel": shopify_pixel,
                "gtm_container_path": gtm_container_path,
                "data_layer_example": data_layer_example,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        script_url = d.pop("script_url")

        snippet_html = d.pop("snippet_html")

        conversion_example = d.pop("conversion_example")

        shopify_pixel = d.pop("shopify_pixel")

        gtm_container_path = d.pop("gtm_container_path")

        data_layer_example = d.pop("data_layer_example")

        ads_site_tag_install = cls(
            script_url=script_url,
            snippet_html=snippet_html,
            conversion_example=conversion_example,
            shopify_pixel=shopify_pixel,
            gtm_container_path=gtm_container_path,
            data_layer_example=data_layer_example,
        )

        ads_site_tag_install.additional_properties = d
        return ads_site_tag_install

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
