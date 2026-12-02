from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_translation_document_fields import SiteTranslationDocumentFields


T = TypeVar("T", bound="SiteTranslationDocument")


@_attrs_define
class SiteTranslationDocument:
    """
    Attributes:
        document (str): `<doc_type>:<remote_id>` — what the site matches its own post against. Example: page:42.
        fields (SiteTranslationDocumentFields): Translated fields keyed by name (`title`, `body`, `excerpt`, `slug`). A
            field with no translation yet is ABSENT, never present and empty.
    """

    document: str
    fields: SiteTranslationDocumentFields

    def to_dict(self) -> dict[str, Any]:
        document = self.document

        fields = self.fields.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "document": document,
                "fields": fields,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_translation_document_fields import SiteTranslationDocumentFields  # noqa: PLC0415

        d = dict(src_dict)
        document = d.pop("document")

        fields = SiteTranslationDocumentFields.from_dict(d.pop("fields"))

        site_translation_document = cls(
            document=document,
            fields=fields,
        )

        return site_translation_document
