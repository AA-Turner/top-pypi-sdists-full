from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerBrandPalette")


@_attrs_define
class ResellerBrandPalette:
    """Named design-system colour tokens, `{token: "#rrggbb"}`, over the closed set in `palette_tokens`.

    ⛔ Hex only, and that is a security boundary rather than a formatting rule: a CSS colour is a grammar including
    `url()`, `var()` and `image-set()`, so "any valid CSS colour" would accept an expression into a stylesheet served on
    somebody else's domain. A hex triple cannot reference anything.

    ⭐ `accent` is adopted from `primary_colour` when you do not name one, and `accent_ink` — the colour of text ON the
    accent — is **derived** from luminance rather than chosen. The commonest way a white-label panel looks broken is
    white label text on a pale brand colour, so that combination is not representable.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reseller_brand_palette = cls()

        reseller_brand_palette.additional_properties = d
        return reseller_brand_palette

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
