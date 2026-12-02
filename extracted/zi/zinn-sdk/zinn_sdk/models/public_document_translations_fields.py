from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicDocumentTranslationsFields")


@_attrs_define
class PublicDocumentTranslationsFields:
    """`field -> translated text`, flat. The field names are the ones the CMS walker (`cms/src/lib/snapshotKeys.ts`)
    assigns when it collects a document's translatable leaves, so the consumer applies them with that same walker rather
    than by matching on shape. An empty object means the pipeline has not produced any `up_to_date` text for this
    document yet, which is a normal state and not an error.

        Example:
            {'hero.title': 'Jede Art zu hosten', 'title': 'Hosting'}

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        public_document_translations_fields = cls()

        public_document_translations_fields.additional_properties = d
        return public_document_translations_fields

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
