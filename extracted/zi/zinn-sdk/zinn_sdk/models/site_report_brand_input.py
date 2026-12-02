from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteReportBrandInput")


@_attrs_define
class SiteReportBrandInput:
    """The agency's look on this client's report and e-mail (the plugin's white label), and the client's own logo.

    Attributes:
        name (str | Unset):
        agency_name (str | Unset):
        website (str | Unset):
        colour (str | Unset):
        accent (str | Unset):
        intro (str | Unset):
        footer (str | Unset):
        from_name (str | Unset):
        reply_to (str | Unset):
        logo (str | Unset): Base64 PNG/JPEG/WebP, at most 256 KB decoded; empty string removes it, absent keeps it.
        client_logo (str | Unset): The client's own mark, same rules.
    """

    name: str | Unset = UNSET
    agency_name: str | Unset = UNSET
    website: str | Unset = UNSET
    colour: str | Unset = UNSET
    accent: str | Unset = UNSET
    intro: str | Unset = UNSET
    footer: str | Unset = UNSET
    from_name: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    logo: str | Unset = UNSET
    client_logo: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        agency_name = self.agency_name

        website = self.website

        colour = self.colour

        accent = self.accent

        intro = self.intro

        footer = self.footer

        from_name = self.from_name

        reply_to = self.reply_to

        logo = self.logo

        client_logo = self.client_logo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if agency_name is not UNSET:
            field_dict["agency_name"] = agency_name
        if website is not UNSET:
            field_dict["website"] = website
        if colour is not UNSET:
            field_dict["colour"] = colour
        if accent is not UNSET:
            field_dict["accent"] = accent
        if intro is not UNSET:
            field_dict["intro"] = intro
        if footer is not UNSET:
            field_dict["footer"] = footer
        if from_name is not UNSET:
            field_dict["from_name"] = from_name
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if logo is not UNSET:
            field_dict["logo"] = logo
        if client_logo is not UNSET:
            field_dict["client_logo"] = client_logo

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        agency_name = d.pop("agency_name", UNSET)

        website = d.pop("website", UNSET)

        colour = d.pop("colour", UNSET)

        accent = d.pop("accent", UNSET)

        intro = d.pop("intro", UNSET)

        footer = d.pop("footer", UNSET)

        from_name = d.pop("from_name", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        logo = d.pop("logo", UNSET)

        client_logo = d.pop("client_logo", UNSET)

        site_report_brand_input = cls(
            name=name,
            agency_name=agency_name,
            website=website,
            colour=colour,
            accent=accent,
            intro=intro,
            footer=footer,
            from_name=from_name,
            reply_to=reply_to,
            logo=logo,
            client_logo=client_logo,
        )

        site_report_brand_input.additional_properties = d
        return site_report_brand_input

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
