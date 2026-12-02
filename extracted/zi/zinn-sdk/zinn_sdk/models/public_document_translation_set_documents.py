from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_document_translation_set_documents_additional_property import (
        PublicDocumentTranslationSetDocumentsAdditionalProperty,
    )


T = TypeVar("T", bound="PublicDocumentTranslationSetDocuments")


@_attrs_define
class PublicDocumentTranslationSetDocuments:
    """`object_ref -> (field -> translated text)`. **Every `object_ref` the caller asked for is a key**, even when its
    inner object is empty — an omitted key would be indistinguishable from a document the caller forgot to request,
    which silently serves English. The field names are the ones the CMS walker (`cms/src/lib/snapshotKeys.ts`) assigns,
    so a consumer applies them with that same walker rather than by matching on shape.

        Example:
            {'page:hosting': {'hero.title': 'Jede Art zu hosten', 'title': 'Hosting'}, 'page:pricing': {}}

    """

    additional_properties: dict[str, PublicDocumentTranslationSetDocumentsAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_document_translation_set_documents_additional_property import (
            PublicDocumentTranslationSetDocumentsAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        public_document_translation_set_documents = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = PublicDocumentTranslationSetDocumentsAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        public_document_translation_set_documents.additional_properties = additional_properties
        return public_document_translation_set_documents

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> PublicDocumentTranslationSetDocumentsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: PublicDocumentTranslationSetDocumentsAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
