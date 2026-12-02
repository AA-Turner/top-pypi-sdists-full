from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BrandFontInstall")


@_attrs_define
class BrandFontInstall:
    """
    Attributes:
        family (str):
        faces (int): How many `@font-face` files were stored. ⛔ Never zero on success — a family that returns no usable
            files is a refusal, because "installed 0 faces" and "this family does not exist" look identical and only one of
            them is safe to act on.
        css_url (str): The stylesheet, served from our origin.
    """

    family: str
    faces: int
    css_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        family = self.family

        faces = self.faces

        css_url = self.css_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "family": family,
                "faces": faces,
                "css_url": css_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        family = d.pop("family")

        faces = d.pop("faces")

        css_url = d.pop("css_url")

        brand_font_install = cls(
            family=family,
            faces=faces,
            css_url=css_url,
        )

        brand_font_install.additional_properties = d
        return brand_font_install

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
