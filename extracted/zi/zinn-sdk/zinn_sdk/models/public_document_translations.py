from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_document_translations_fields import PublicDocumentTranslationsFields


T = TypeVar("T", bound="PublicDocumentTranslations")


@_attrs_define
class PublicDocumentTranslations:
    """
    Attributes:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (str): The document these fields belong to, echoed back. Example: page:hosting.
        fields (PublicDocumentTranslationsFields): `field -> translated text`, flat. The field names are the ones the
            CMS walker (`cms/src/lib/snapshotKeys.ts`) assigns when it collects a document's translatable leaves, so the
            consumer applies them with that same walker rather than by matching on shape. An empty object means the pipeline
            has not produced any `up_to_date` text for this document yet, which is a normal state and not an error. Example:
            {'hero.title': 'Jede Art zu hosten', 'title': 'Hosting'}.
    """

    locale: str
    object_ref: str
    fields: PublicDocumentTranslationsFields
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        object_ref = self.object_ref

        fields = self.fields.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "object_ref": object_ref,
                "fields": fields,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_document_translations_fields import PublicDocumentTranslationsFields  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        object_ref = d.pop("object_ref")

        fields = PublicDocumentTranslationsFields.from_dict(d.pop("fields"))

        public_document_translations = cls(
            locale=locale,
            object_ref=object_ref,
            fields=fields,
        )

        public_document_translations.additional_properties = d
        return public_document_translations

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
