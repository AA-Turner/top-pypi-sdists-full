from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mailbox_import_status import MailboxImportStatus

if TYPE_CHECKING:
    from ..models.mailbox_import_folder import MailboxImportFolder


T = TypeVar("T", bound="MailboxImport")


@_attrs_define
class MailboxImport:
    """One import of mail from another provider into a mailbox. Never carries a password.

    Attributes:
        id (UUID):
        mailbox_id (UUID):
        status (MailboxImportStatus):
        source_host (str):
        source_port (int):
        source_username (str):
        messages_copied (int):
        folders (list[MailboxImportFolder]):
        folders_skipped (list[str]): Folders not copied on purpose (Trash, Spam, All Mail).
        error_code (str): Why a failed import failed: `source_login_refused`, `source_host_refused`,
            `source_unreachable`, `source_secret_missing`, `destination_refused`, `copy_failed`, `not_started`; empty
            otherwise.
        last_synced_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        auto_finish_at (datetime.datetime | None): When an open import finishes by itself.
        created_at (datetime.datetime):
    """

    id: UUID
    mailbox_id: UUID
    status: MailboxImportStatus
    source_host: str
    source_port: int
    source_username: str
    messages_copied: int
    folders: list[MailboxImportFolder]
    folders_skipped: list[str]
    error_code: str
    last_synced_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    auto_finish_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        mailbox_id = str(self.mailbox_id)

        status = self.status.value

        source_host = self.source_host

        source_port = self.source_port

        source_username = self.source_username

        messages_copied = self.messages_copied

        folders = []
        for folders_item_data in self.folders:
            folders_item = folders_item_data.to_dict()
            folders.append(folders_item)

        folders_skipped = self.folders_skipped

        error_code = self.error_code

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        auto_finish_at: None | str
        if isinstance(self.auto_finish_at, datetime.datetime):
            auto_finish_at = self.auto_finish_at.isoformat()
        else:
            auto_finish_at = self.auto_finish_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "mailbox_id": mailbox_id,
                "status": status,
                "source_host": source_host,
                "source_port": source_port,
                "source_username": source_username,
                "messages_copied": messages_copied,
                "folders": folders,
                "folders_skipped": folders_skipped,
                "error_code": error_code,
                "last_synced_at": last_synced_at,
                "finished_at": finished_at,
                "auto_finish_at": auto_finish_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mailbox_import_folder import MailboxImportFolder  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        mailbox_id = UUID(d.pop("mailbox_id"))

        status = MailboxImportStatus(d.pop("status"))

        source_host = d.pop("source_host")

        source_port = d.pop("source_port")

        source_username = d.pop("source_username")

        messages_copied = d.pop("messages_copied")

        folders = []
        _folders = d.pop("folders")
        for folders_item_data in _folders:
            folders_item = MailboxImportFolder.from_dict(folders_item_data)

            folders.append(folders_item)

        folders_skipped = cast(list[str], d.pop("folders_skipped"))

        error_code = d.pop("error_code")

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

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

        def _parse_auto_finish_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_finish_at_type_0 = datetime.datetime.fromisoformat(data)

                return auto_finish_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        auto_finish_at = _parse_auto_finish_at(d.pop("auto_finish_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        mailbox_import = cls(
            id=id,
            mailbox_id=mailbox_id,
            status=status,
            source_host=source_host,
            source_port=source_port,
            source_username=source_username,
            messages_copied=messages_copied,
            folders=folders,
            folders_skipped=folders_skipped,
            error_code=error_code,
            last_synced_at=last_synced_at,
            finished_at=finished_at,
            auto_finish_at=auto_finish_at,
            created_at=created_at,
        )

        mailbox_import.additional_properties = d
        return mailbox_import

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
