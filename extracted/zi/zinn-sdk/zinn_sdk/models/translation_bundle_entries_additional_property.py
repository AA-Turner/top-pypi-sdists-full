from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.translation_bundle_entry import TranslationBundleEntry


T = TypeVar("T", bound="TranslationBundleEntriesAdditionalProperty")


@_attrs_define
class TranslationBundleEntriesAdditionalProperty:
    additional_properties: dict[str, TranslationBundleEntry] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translation_bundle_entry import TranslationBundleEntry  # noqa: PLC0415

        d = dict(src_dict)
        translation_bundle_entries_additional_property = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = TranslationBundleEntry.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        translation_bundle_entries_additional_property.additional_properties = additional_properties
        return translation_bundle_entries_additional_property

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> TranslationBundleEntry:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: TranslationBundleEntry) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
