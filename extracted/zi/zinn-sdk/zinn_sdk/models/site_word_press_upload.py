from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_word_press_upload_kind import SiteWordPressUploadKind
from ..models.site_word_press_upload_status import SiteWordPressUploadStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressUpload")


@_attrs_define
class SiteWordPressUpload:
    """One resumable plugin/theme upload. Bound to one site of one organisation; expires 24 hours after it was started
    unless completed.

        Attributes:
            id (UUID):
            kind (SiteWordPressUploadKind):
            status (SiteWordPressUploadStatus):
            size (int):
            part_size (int): Bytes per part, chosen by the platform. Every part but the last is exactly this long.
            part_count (int):
            file_name (str):
            activate (bool):
            message (str): On `failed`, what went wrong, written for the customer. Empty otherwise.
            expires_at (datetime.datetime):
            created_at (datetime.datetime):
            finished_at (datetime.datetime | None):
            message_key (str | Unset): The refusal key of `message` when it is one a screen can show in the reader's
                language (a database import refused for a client command, or one that could not be loaded and changed nothing).
                Empty otherwise.
            received_parts (list[int] | Unset): Present while `open` — the part numbers already stored.
    """

    id: UUID
    kind: SiteWordPressUploadKind
    status: SiteWordPressUploadStatus
    size: int
    part_size: int
    part_count: int
    file_name: str
    activate: bool
    message: str
    expires_at: datetime.datetime
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    message_key: str | Unset = UNSET
    received_parts: list[int] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        status = self.status.value

        size = self.size

        part_size = self.part_size

        part_count = self.part_count

        file_name = self.file_name

        activate = self.activate

        message = self.message

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        message_key = self.message_key

        received_parts: list[int] | Unset = UNSET
        if not isinstance(self.received_parts, Unset):
            received_parts = self.received_parts

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "status": status,
                "size": size,
                "part_size": part_size,
                "part_count": part_count,
                "file_name": file_name,
                "activate": activate,
                "message": message,
                "expires_at": expires_at,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )
        if message_key is not UNSET:
            field_dict["message_key"] = message_key
        if received_parts is not UNSET:
            field_dict["received_parts"] = received_parts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SiteWordPressUploadKind(d.pop("kind"))

        status = SiteWordPressUploadStatus(d.pop("status"))

        size = d.pop("size")

        part_size = d.pop("part_size")

        part_count = d.pop("part_count")

        file_name = d.pop("file_name")

        activate = d.pop("activate")

        message = d.pop("message")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        message_key = d.pop("message_key", UNSET)

        received_parts = cast(list[int], d.pop("received_parts", UNSET))

        site_word_press_upload = cls(
            id=id,
            kind=kind,
            status=status,
            size=size,
            part_size=part_size,
            part_count=part_count,
            file_name=file_name,
            activate=activate,
            message=message,
            expires_at=expires_at,
            created_at=created_at,
            finished_at=finished_at,
            message_key=message_key,
            received_parts=received_parts,
        )

        return site_word_press_upload
