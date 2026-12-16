from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetPublicSocialApprovalPageResponse200Brand")


@_attrs_define
class GetPublicSocialApprovalPageResponse200Brand:
    """
    Attributes:
        name (str | Unset):
        logo_url (str | Unset):
        primary_colour (str | Unset):
        is_white_label (bool | Unset):
    """

    name: str | Unset = UNSET
    logo_url: str | Unset = UNSET
    primary_colour: str | Unset = UNSET
    is_white_label: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        is_white_label = self.is_white_label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if logo_url is not UNSET:
            field_dict["logo_url"] = logo_url
        if primary_colour is not UNSET:
            field_dict["primary_colour"] = primary_colour
        if is_white_label is not UNSET:
            field_dict["is_white_label"] = is_white_label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        logo_url = d.pop("logo_url", UNSET)

        primary_colour = d.pop("primary_colour", UNSET)

        is_white_label = d.pop("is_white_label", UNSET)

        get_public_social_approval_page_response_200_brand = cls(
            name=name,
            logo_url=logo_url,
            primary_colour=primary_colour,
            is_white_label=is_white_label,
        )

        get_public_social_approval_page_response_200_brand.additional_properties = d
        return get_public_social_approval_page_response_200_brand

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
