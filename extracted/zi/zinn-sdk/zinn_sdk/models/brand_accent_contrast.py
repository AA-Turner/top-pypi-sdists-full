from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BrandAccentContrast")


@_attrs_define
class BrandAccentContrast:
    """How readable your accent colour is, and the ink we will paint on it.

    ⚠️ **Reported, never enforced.** A legitimate corporate colour can be mid-grey, and refusing to save it would send
    you to support rather than to a better colour. What we do not do is let you set it without knowing.

        Attributes:
            accent (str):
            ink (str): Derived from luminance, not chosen — see `palette`.
            ratio (float): WCAG 2.2 contrast ratio, 1.0 to 21.0.
            meets_aa (bool): `ratio >= 4.5`. ⭐ True when no colour is chosen at all: the design system's own pair is
                accessible and that is what will render, so a warning there would be a false alarm on a screen nobody has
                touched.
    """

    accent: str
    ink: str
    ratio: float
    meets_aa: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accent = self.accent

        ink = self.ink

        ratio = self.ratio

        meets_aa = self.meets_aa

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accent": accent,
                "ink": ink,
                "ratio": ratio,
                "meets_aa": meets_aa,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accent = d.pop("accent")

        ink = d.pop("ink")

        ratio = d.pop("ratio")

        meets_aa = d.pop("meets_aa")

        brand_accent_contrast = cls(
            accent=accent,
            ink=ink,
            ratio=ratio,
            meets_aa=meets_aa,
        )

        brand_accent_contrast.additional_properties = d
        return brand_accent_contrast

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
