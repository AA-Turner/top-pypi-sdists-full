from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.xero_sync_document import XeroSyncDocument
    from ..models.xero_sync_source_document import XeroSyncSourceDocument


T = TypeVar("T", bound="XeroSyncPreview")


@_attrs_define
class XeroSyncPreview:
    """
    Attributes:
        period_start (datetime.date):
        period_end (datetime.date):
        unmapped_treatments (list[str]): Tax treatments this platform produced that no configured Xero rate covers. ⛔
            Reported rather than guessed at — the owner asked to be told what his rate list does not cover.
        documents (list[XeroSyncDocument]):
        unknown_country_documents (list[str]): Numbers of the documents that would post tagged `Country = Unknown`.
        source_documents (list[XeroSyncSourceDocument]): Q46 — every invoice and credit note that WOULD post, with the
            summary document it rolls into. The owner's line-by-line check before posting is switched on.
        excluded_documents (list[XeroSyncSourceDocument]): Q46 — documents kept OUT of Xero because their organisation
            is ours: a root staff org (`excluded_reason: staff_org`) or one flagged `internal` (`excluded_reason:
            internal_org`, set by `manage.py set_org_internal`). Never a name match, and never dropped silently.
    """

    period_start: datetime.date
    period_end: datetime.date
    unmapped_treatments: list[str]
    documents: list[XeroSyncDocument]
    unknown_country_documents: list[str]
    source_documents: list[XeroSyncSourceDocument]
    excluded_documents: list[XeroSyncSourceDocument]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        unmapped_treatments = self.unmapped_treatments

        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        unknown_country_documents = self.unknown_country_documents

        source_documents = []
        for source_documents_item_data in self.source_documents:
            source_documents_item = source_documents_item_data.to_dict()
            source_documents.append(source_documents_item)

        excluded_documents = []
        for excluded_documents_item_data in self.excluded_documents:
            excluded_documents_item = excluded_documents_item_data.to_dict()
            excluded_documents.append(excluded_documents_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
                "unmapped_treatments": unmapped_treatments,
                "documents": documents,
                "unknown_country_documents": unknown_country_documents,
                "source_documents": source_documents,
                "excluded_documents": excluded_documents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_sync_document import XeroSyncDocument  # noqa: PLC0415
        from ..models.xero_sync_source_document import XeroSyncSourceDocument  # noqa: PLC0415

        d = dict(src_dict)
        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        unmapped_treatments = cast(list[str], d.pop("unmapped_treatments"))

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = XeroSyncDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        unknown_country_documents = cast(list[str], d.pop("unknown_country_documents"))

        source_documents = []
        _source_documents = d.pop("source_documents")
        for source_documents_item_data in _source_documents:
            source_documents_item = XeroSyncSourceDocument.from_dict(source_documents_item_data)

            source_documents.append(source_documents_item)

        excluded_documents = []
        _excluded_documents = d.pop("excluded_documents")
        for excluded_documents_item_data in _excluded_documents:
            excluded_documents_item = XeroSyncSourceDocument.from_dict(excluded_documents_item_data)

            excluded_documents.append(excluded_documents_item)

        xero_sync_preview = cls(
            period_start=period_start,
            period_end=period_end,
            unmapped_treatments=unmapped_treatments,
            documents=documents,
            unknown_country_documents=unknown_country_documents,
            source_documents=source_documents,
            excluded_documents=excluded_documents,
        )

        xero_sync_preview.additional_properties = d
        return xero_sync_preview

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
