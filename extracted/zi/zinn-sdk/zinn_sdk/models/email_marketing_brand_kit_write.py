from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingBrandKitWrite")


@_attrs_define
class EmailMarketingBrandKitWrite:
    """
    Attributes:
        source_url (str | Unset):
        name (str | Unset):
        logo_url (str | Unset):
        primary_color (str | Unset):
        accent_color (str | Unset):
        font (str | Unset):
        voice (str | Unset):
        apply_to_emails (bool | Unset):
    """

    source_url: str | Unset = UNSET
    name: str | Unset = UNSET
    logo_url: str | Unset = UNSET
    primary_color: str | Unset = UNSET
    accent_color: str | Unset = UNSET
    font: str | Unset = UNSET
    voice: str | Unset = UNSET
    apply_to_emails: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_url = self.source_url

        name = self.name

        logo_url = self.logo_url

        primary_color = self.primary_color

        accent_color = self.accent_color

        font = self.font

        voice = self.voice

        apply_to_emails = self.apply_to_emails

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if source_url is not UNSET:
            field_dict["source_url"] = source_url
        if name is not UNSET:
            field_dict["name"] = name
        if logo_url is not UNSET:
            field_dict["logo_url"] = logo_url
        if primary_color is not UNSET:
            field_dict["primary_color"] = primary_color
        if accent_color is not UNSET:
            field_dict["accent_color"] = accent_color
        if font is not UNSET:
            field_dict["font"] = font
        if voice is not UNSET:
            field_dict["voice"] = voice
        if apply_to_emails is not UNSET:
            field_dict["apply_to_emails"] = apply_to_emails

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_url = d.pop("source_url", UNSET)

        name = d.pop("name", UNSET)

        logo_url = d.pop("logo_url", UNSET)

        primary_color = d.pop("primary_color", UNSET)

        accent_color = d.pop("accent_color", UNSET)

        font = d.pop("font", UNSET)

        voice = d.pop("voice", UNSET)

        apply_to_emails = d.pop("apply_to_emails", UNSET)

        email_marketing_brand_kit_write = cls(
            source_url=source_url,
            name=name,
            logo_url=logo_url,
            primary_color=primary_color,
            accent_color=accent_color,
            font=font,
            voice=voice,
            apply_to_emails=apply_to_emails,
        )

        email_marketing_brand_kit_write.additional_properties = d
        return email_marketing_brand_kit_write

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
