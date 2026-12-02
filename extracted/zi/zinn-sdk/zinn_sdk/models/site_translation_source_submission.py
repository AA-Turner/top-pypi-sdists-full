from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_translation_source_document import SiteTranslationSourceDocument


T = TypeVar("T", bound="SiteTranslationSourceSubmission")


@_attrs_define
class SiteTranslationSourceSubmission:
    """A site's COMPLETE translatable inventory. Anything absent from it is retired, so a partial list deletes the
    translations of everything it leaves out.

        Attributes:
            documents (list[SiteTranslationSourceDocument]):
    """

    documents: list[SiteTranslationSourceDocument]

    def to_dict(self) -> dict[str, Any]:
        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "documents": documents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_translation_source_document import SiteTranslationSourceDocument  # noqa: PLC0415

        d = dict(src_dict)
        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = SiteTranslationSourceDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        site_translation_source_submission = cls(
            documents=documents,
        )

        return site_translation_source_submission
