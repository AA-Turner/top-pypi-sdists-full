from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_support_product import PluginSupportProduct
from ..types import UNSET, Unset

T = TypeVar("T", bound="ShowcaseRequestInput")


@_attrs_define
class ShowcaseRequestInput:
    """
    Attributes:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a registry entry in
            `engine/pluginsupport/products.py`, not a new endpoint.
        site_url (str): The site's address (`https://` is assumed when missing). Stored without query or fragment.
        site_name (str):
        description (str): A sentence or two about the site.
        email (str):
        consent (bool): Must be literally `true` — the visitor agreed to the site being shown publicly.
        name (str | Unset): The sender's own name.
        locale (str | Unset): The page language (`ar`, `pt-BR`).
        website (str | Unset): The honeypot. Leave empty; a filled one answers `202` and stores nothing.
    """

    product: PluginSupportProduct
    site_url: str
    site_name: str
    description: str
    email: str
    consent: bool
    name: str | Unset = UNSET
    locale: str | Unset = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product.value

        site_url = self.site_url

        site_name = self.site_name

        description = self.description

        email = self.email

        consent = self.consent

        name = self.name

        locale = self.locale

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "site_url": site_url,
                "site_name": site_name,
                "description": description,
                "email": email,
                "consent": consent,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if website is not UNSET:
            field_dict["website"] = website

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product = PluginSupportProduct(d.pop("product"))

        site_url = d.pop("site_url")

        site_name = d.pop("site_name")

        description = d.pop("description")

        email = d.pop("email")

        consent = d.pop("consent")

        name = d.pop("name", UNSET)

        locale = d.pop("locale", UNSET)

        website = d.pop("website", UNSET)

        showcase_request_input = cls(
            product=product,
            site_url=site_url,
            site_name=site_name,
            description=description,
            email=email,
            consent=consent,
            name=name,
            locale=locale,
            website=website,
        )

        showcase_request_input.additional_properties = d
        return showcase_request_input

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
