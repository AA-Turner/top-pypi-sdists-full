from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_attachment_scan_state import TicketAttachmentScanState

T = TypeVar("T", bound="TicketAttachment")


@_attrs_define
class TicketAttachment:
    """One file on a ticket message.

    ⛔⛔ `downloadable` is the only thing a client may use to decide whether to offer a link, and it is `true` **only**
    when the malware scan has passed. `pending`, `infected` and `error` are all not-downloadable — including for staff.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            filename (str): The name the uploader's machine gave it. ⛔ Display only — it is attacker-controlled text and is
                never used to build a storage path.
            content_type (str):
            size_bytes (int):
            scan_state (TicketAttachmentScanState): `pending` — uploaded, not yet scanned. `clean` — the only servable
                state. `infected` — the scanner found something; the row survives as evidence and the bytes never leave. `error`
                — the scanner could not answer, which fails **closed**: an unscannable file is not a clean file.
            downloadable (bool): Whether these bytes may be served. True only for `clean`.
    """

    id: UUID
    filename: str
    content_type: str
    size_bytes: int
    scan_state: TicketAttachmentScanState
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

        scan_state = TicketAttachmentScanState(d.pop("scan_state"))

        downloadable = d.pop("downloadable")

        ticket_attachment = cls(
            id=id,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            scan_state=scan_state,
            downloadable=downloadable,
        )

        ticket_attachment.additional_properties = d
        return ticket_attachment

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
