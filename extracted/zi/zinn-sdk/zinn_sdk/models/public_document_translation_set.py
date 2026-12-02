from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_document_translation_set_documents import PublicDocumentTranslationSetDocuments


T = TypeVar("T", bound="PublicDocumentTranslationSet")


@_attrs_define
class PublicDocumentTranslationSet:
    """
    Attributes:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        documents (PublicDocumentTranslationSetDocuments): `object_ref -> (field -> translated text)`. **Every
            `object_ref` the caller asked for is a key**, even when its inner object is empty — an omitted key would be
            indistinguishable from a document the caller forgot to request, which silently serves English. The field names
            are the ones the CMS walker (`cms/src/lib/snapshotKeys.ts`) assigns, so a consumer applies them with that same
            walker rather than by matching on shape. Example: {'page:hosting': {'hero.title': 'Jede Art zu hosten', 'title':
            'Hosting'}, 'page:pricing': {}}.
    """

    locale: str
    documents: PublicDocumentTranslationSetDocuments
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        documents = self.documents.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "documents": documents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_document_translation_set_documents import PublicDocumentTranslationSetDocuments  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        documents = PublicDocumentTranslationSetDocuments.from_dict(d.pop("documents"))

        public_document_translation_set = cls(
            locale=locale,
            documents=documents,
        )

        public_document_translation_set.additional_properties = d
        return public_document_translation_set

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
