from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mailbox_restore_status import MailboxRestoreStatus

T = TypeVar("T", bound="MailboxRestore")


@_attrs_define
class MailboxRestore:
    """One restore of a mailbox from a backup (hourly or nightly) into a side folder.

    Attributes:
        id (UUID):
        mailbox_id (UUID):
        point (datetime.datetime):
        folder (str):
        status (MailboxRestoreStatus):
        messages_copied (int):
        folders_skipped (list[str]):
        error_code (str): Why a failed restore failed: `box_failed`, `backup_unreachable`, `backup_unreadable`,
            `mailbox_not_in_backup`, `destination_refused`, `copy_failed`, `not_started`; empty otherwise.
        finished_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    mailbox_id: UUID
    point: datetime.datetime
    folder: str
    status: MailboxRestoreStatus
    messages_copied: int
    folders_skipped: list[str]
    error_code: str
    finished_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        mailbox_id = str(self.mailbox_id)

        point = self.point.isoformat()

        folder = self.folder

        status = self.status.value

        messages_copied = self.messages_copied

        folders_skipped = self.folders_skipped

        error_code = self.error_code

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "mailbox_id": mailbox_id,
                "point": point,
                "folder": folder,
                "status": status,
                "messages_copied": messages_copied,
                "folders_skipped": folders_skipped,
                "error_code": error_code,
                "finished_at": finished_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        mailbox_id = UUID(d.pop("mailbox_id"))

        point = datetime.datetime.fromisoformat(d.pop("point"))

        folder = d.pop("folder")

        status = MailboxRestoreStatus(d.pop("status"))

        messages_copied = d.pop("messages_copied")

        folders_skipped = cast(list[str], d.pop("folders_skipped"))

        error_code = d.pop("error_code")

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

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        mailbox_restore = cls(
            id=id,
            mailbox_id=mailbox_id,
            point=point,
            folder=folder,
            status=status,
            messages_copied=messages_copied,
            folders_skipped=folders_skipped,
            error_code=error_code,
            finished_at=finished_at,
            created_at=created_at,
        )

        mailbox_restore.additional_properties = d
        return mailbox_restore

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
