from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.backup_fleet_row_state import BackupFleetRowState

T = TypeVar("T", bound="BackupFleetRow")


@_attrs_define
class BackupFleetRow:
    """One site's row in the Backups hub fleet table.

    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        primary_domain (str):
        state (BackupFleetRowState):
        last_backup_at (datetime.datetime | None): When the newest stored backup was taken; null when none was ever
            stored.
        last_backup_size_bytes (int | None):
        last_attempt_status (None | str): How the newest finished attempt ended (`stored`, `on_host`, `failed`,
            `expired`).
        last_attempt_at (datetime.datetime | None):
        in_progress (bool):
        last_restore_test_at (datetime.datetime | None):
        last_restore_test_outcome (None | str): `passed`, `failed` or `skipped`; null when no restore test ran yet.
    """

    site_id: UUID
    org_id: UUID
    name: str
    primary_domain: str
    state: BackupFleetRowState
    last_backup_at: datetime.datetime | None
    last_backup_size_bytes: int | None
    last_attempt_status: None | str
    last_attempt_at: datetime.datetime | None
    in_progress: bool
    last_restore_test_at: datetime.datetime | None
    last_restore_test_outcome: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        org_id = str(self.org_id)

        name = self.name

        primary_domain = self.primary_domain

        state = self.state.value

        last_backup_at: None | str
        if isinstance(self.last_backup_at, datetime.datetime):
            last_backup_at = self.last_backup_at.isoformat()
        else:
            last_backup_at = self.last_backup_at

        last_backup_size_bytes: int | None
        last_backup_size_bytes = self.last_backup_size_bytes

        last_attempt_status: None | str
        last_attempt_status = self.last_attempt_status

        last_attempt_at: None | str
        if isinstance(self.last_attempt_at, datetime.datetime):
            last_attempt_at = self.last_attempt_at.isoformat()
        else:
            last_attempt_at = self.last_attempt_at

        in_progress = self.in_progress

        last_restore_test_at: None | str
        if isinstance(self.last_restore_test_at, datetime.datetime):
            last_restore_test_at = self.last_restore_test_at.isoformat()
        else:
            last_restore_test_at = self.last_restore_test_at

        last_restore_test_outcome: None | str
        last_restore_test_outcome = self.last_restore_test_outcome

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "org_id": org_id,
                "name": name,
                "primary_domain": primary_domain,
                "state": state,
                "last_backup_at": last_backup_at,
                "last_backup_size_bytes": last_backup_size_bytes,
                "last_attempt_status": last_attempt_status,
                "last_attempt_at": last_attempt_at,
                "in_progress": in_progress,
                "last_restore_test_at": last_restore_test_at,
                "last_restore_test_outcome": last_restore_test_outcome,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        primary_domain = d.pop("primary_domain")

        state = BackupFleetRowState(d.pop("state"))

        def _parse_last_backup_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_backup_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_backup_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_backup_at = _parse_last_backup_at(d.pop("last_backup_at"))

        def _parse_last_backup_size_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        last_backup_size_bytes = _parse_last_backup_size_bytes(d.pop("last_backup_size_bytes"))

        def _parse_last_attempt_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_attempt_status = _parse_last_attempt_status(d.pop("last_attempt_status"))

        def _parse_last_attempt_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempt_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempt_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempt_at = _parse_last_attempt_at(d.pop("last_attempt_at"))

        in_progress = d.pop("in_progress")

        def _parse_last_restore_test_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_restore_test_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_restore_test_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_restore_test_at = _parse_last_restore_test_at(d.pop("last_restore_test_at"))

        def _parse_last_restore_test_outcome(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_restore_test_outcome = _parse_last_restore_test_outcome(d.pop("last_restore_test_outcome"))

        backup_fleet_row = cls(
            site_id=site_id,
            org_id=org_id,
            name=name,
            primary_domain=primary_domain,
            state=state,
            last_backup_at=last_backup_at,
            last_backup_size_bytes=last_backup_size_bytes,
            last_attempt_status=last_attempt_status,
            last_attempt_at=last_attempt_at,
            in_progress=in_progress,
            last_restore_test_at=last_restore_test_at,
            last_restore_test_outcome=last_restore_test_outcome,
        )

        backup_fleet_row.additional_properties = d
        return backup_fleet_row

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
