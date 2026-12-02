from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_support_deflect_request_surface import PublicSupportDeflectRequestSurface
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicSupportDeflectRequest")


@_attrs_define
class PublicSupportDeflectRequest:
    """
    Attributes:
        question (str):
        surface (PublicSupportDeflectRequestSurface):
        locale (str | Unset):
        product (str | Unset):
        category (str | Unset):
    """

    question: str
    surface: PublicSupportDeflectRequestSurface
    locale: str | Unset = UNSET
    product: str | Unset = UNSET
    category: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        surface = self.surface.value

        locale = self.locale

        product = self.product

        category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
                "surface": surface,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if product is not UNSET:
            field_dict["product"] = product
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        question = d.pop("question")

        surface = PublicSupportDeflectRequestSurface(d.pop("surface"))

        locale = d.pop("locale", UNSET)

        product = d.pop("product", UNSET)

        category = d.pop("category", UNSET)

        public_support_deflect_request = cls(
            question=question,
            surface=surface,
            locale=locale,
            product=product,
            category=category,
        )

        public_support_deflect_request.additional_properties = d
        return public_support_deflect_request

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
