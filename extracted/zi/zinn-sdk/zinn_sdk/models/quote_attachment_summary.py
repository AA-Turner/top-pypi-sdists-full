from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.quote_attachment_summary_scan_state import QuoteAttachmentSummaryScanState

T = TypeVar("T", bound="QuoteAttachmentSummary")


@_attrs_define
class QuoteAttachmentSummary:
    """One file on a quote request, as staff see it.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        filename (str): The name the uploader gave it — display ONLY. It is never part of the storage key.
        content_type (str): What the bytes ACTUALLY are, from magic-byte verification — never the header the uploader
            declared.
        size_bytes (int):
        scan_state (QuoteAttachmentSummaryScanState): ⛔ Rendered even when the file cannot be opened: `pending` means
            *wait a minute* and `infected` means *this stranger sent us malware*, and a greyed-out filename says neither.
        downloadable (bool): ⛔⛔ The API's verdict, and the ONLY thing that may offer a download. It is `scan_state ==
            clean` and nothing else — for staff too. A client that infers this from any other field has undone the control.
    """

    id: UUID
    filename: str
    content_type: str
    size_bytes: int
    scan_state: QuoteAttachmentSummaryScanState
    downloadable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        filename = self.filename

        content_type = self.content_type

        size_bytes = self.size_bytes

        scan_state = self.scan_state.value

        downloadable = self.downloadable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
                "scan_state": scan_state,
                "downloadable": downloadable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        filename = d.pop("filename")

        content_type = d.pop("content_type")

        size_bytes = d.pop("size_bytes")

        scan_state = QuoteAttachmentSummaryScanState(d.pop("scan_state"))

        downloadable = d.pop("downloadable")

        quote_attachment_summary = cls(
            id=id,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            scan_state=scan_state,
            downloadable=downloadable,
        )

        quote_attachment_summary.additional_properties = d
        return quote_attachment_summary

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
