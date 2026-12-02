from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_translation_document import SiteTranslationDocument


T = TypeVar("T", bound="SiteTranslationBundle")


@_attrs_define
class SiteTranslationBundle:
    """
    Attributes:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        documents (list[SiteTranslationDocument]):
        ready (int):
        total (int):
    """

    locale: str
    documents: list[SiteTranslationDocument]
    ready: int
    total: int

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        ready = self.ready

        total = self.total

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "locale": locale,
                "documents": documents,
                "ready": ready,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_translation_document import SiteTranslationDocument  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = SiteTranslationDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        ready = d.pop("ready")

        total = d.pop("total")

        site_translation_bundle = cls(
            locale=locale,
            documents=documents,
            ready=ready,
            total=total,
        )

        return site_translation_bundle
