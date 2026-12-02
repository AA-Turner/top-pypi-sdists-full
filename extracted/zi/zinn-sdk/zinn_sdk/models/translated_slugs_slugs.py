from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.translated_slugs_slugs_additional_property import TranslatedSlugsSlugsAdditionalProperty


T = TypeVar("T", bound="TranslatedSlugsSlugs")


@_attrs_define
class TranslatedSlugsSlugs:
    """Canonical `object_ref` -> locale -> translated slug. A locale appears only when its slug is `up_to_date`; anything
    less settled is omitted and the caller falls back to the canonical URL.

        Example:
            {'page:pricing': {'fr': 'tarification', 'de': 'preise', 'ar': 'الأسعار'}}

    """

    additional_properties: dict[str, TranslatedSlugsSlugsAdditionalProperty] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translated_slugs_slugs_additional_property import TranslatedSlugsSlugsAdditionalProperty  # noqa: PLC0415

        d = dict(src_dict)
        translated_slugs_slugs = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = TranslatedSlugsSlugsAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        translated_slugs_slugs.additional_properties = additional_properties
        return translated_slugs_slugs

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> TranslatedSlugsSlugsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: TranslatedSlugsSlugsAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
