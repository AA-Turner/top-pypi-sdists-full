from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsClientPortalBrand")


@_attrs_define
class AdsClientPortalBrand:
    """The brand the client org renders under — the agency's, when it has one.

    Attributes:
        name (str):
        logo_url (str):
        primary_colour (str):
        support_url (str):
        is_white_label (bool):
    """

    name: str
    logo_url: str
    primary_colour: str
    support_url: str
    is_white_label: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        support_url = self.support_url

        is_white_label = self.is_white_label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "logo_url": logo_url,
                "primary_colour": primary_colour,
                "support_url": support_url,
                "is_white_label": is_white_label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        logo_url = d.pop("logo_url")

        primary_colour = d.pop("primary_colour")

        support_url = d.pop("support_url")

        is_white_label = d.pop("is_white_label")

        ads_client_portal_brand = cls(
            name=name,
            logo_url=logo_url,
            primary_colour=primary_colour,
            support_url=support_url,
            is_white_label=is_white_label,
        )

        ads_client_portal_brand.additional_properties = d
        return ads_client_portal_brand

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
