from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteOptinWording")


@_attrs_define
class SiteOptinWording:
    """
    Attributes:
        version (str): Series + locale + sha256 prefix of the exact text.
        locale (str):
        category (str):
        text (str): The box's label, localised, category filled in.
        privacy_label (str):
        privacy_url (str):
    """

    version: str
    locale: str
    category: str
    text: str
    privacy_label: str
    privacy_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        locale = self.locale

        category = self.category

        text = self.text

        privacy_label = self.privacy_label

        privacy_url = self.privacy_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "locale": locale,
                "category": category,
                "text": text,
                "privacy_label": privacy_label,
                "privacy_url": privacy_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        locale = d.pop("locale")

        category = d.pop("category")

        text = d.pop("text")

        privacy_label = d.pop("privacy_label")

        privacy_url = d.pop("privacy_url")

        site_optin_wording = cls(
            version=version,
            locale=locale,
            category=category,
            text=text,
            privacy_label=privacy_label,
            privacy_url=privacy_url,
        )

        site_optin_wording.additional_properties = d
        return site_optin_wording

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
