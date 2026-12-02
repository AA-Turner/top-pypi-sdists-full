from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_image_input_shape import SeoImageInputShape
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoImageInput")


@_attrs_define
class SeoImageInput:
    """
    Attributes:
        prompt (str):
        shape (SeoImageInputShape | Unset):  Default: SeoImageInputShape.LANDSCAPE.
    """

    prompt: str
    shape: SeoImageInputShape | Unset = SeoImageInputShape.LANDSCAPE
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        prompt = self.prompt

        shape: str | Unset = UNSET
        if not isinstance(self.shape, Unset):
            shape = self.shape.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "prompt": prompt,
            }
        )
        if shape is not UNSET:
            field_dict["shape"] = shape

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        prompt = d.pop("prompt")

        _shape = d.pop("shape", UNSET)
        shape: SeoImageInputShape | Unset
        if isinstance(_shape, Unset):
            shape = UNSET
        else:
            shape = SeoImageInputShape(_shape)

        seo_image_input = cls(
            prompt=prompt,
            shape=shape,
        )

        seo_image_input.additional_properties = d
        return seo_image_input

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
