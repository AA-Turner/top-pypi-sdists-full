from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAffiliateLinkBody")


@_attrs_define
class CreateAffiliateLinkBody:
    """
    Attributes:
        slug (str):
        destination_path (str | Unset):  Default: '/'.
        name (str | Unset):
    """

    slug: str
    destination_path: str | Unset = "/"
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        destination_path = self.destination_path

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
            }
        )
        if destination_path is not UNSET:
            field_dict["destination_path"] = destination_path
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        destination_path = d.pop("destination_path", UNSET)

        name = d.pop("name", UNSET)

        create_affiliate_link_body = cls(
            slug=slug,
            destination_path=destination_path,
            name=name,
        )

        create_affiliate_link_body.additional_properties = d
        return create_affiliate_link_body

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
