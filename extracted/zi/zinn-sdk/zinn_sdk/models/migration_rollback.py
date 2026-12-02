from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MigrationRollback")


@_attrs_define
class MigrationRollback:
    """Whether this migration can be put back, and — when it cannot — why not. ⛔⛔ `reason` travels with `available`,
    always. Six different facts render as the same absent button otherwise, and a customer looking at a migration that
    replaced their shop is owed the specific one.

        Attributes:
            available (bool):
            reason (str): A machine code the dashboard localises; `""` when `available` is true. One of
                `nothing_was_replaced`, `already_rolled_back`, `migration_not_finished`, `window_expired`, or
                `no_safety_backup:<state>` — where the tail is the `safety_backup_state`, so one key family covers all four of
                its cases. Example: no_safety_backup:unsupported.
            backup_id (str | Unset): The archive the rollback would restore, or `""`.
            expires_at (datetime.datetime | None | Unset): When the 30-day offer lapses. `null` when the job has no finish
                time yet, which is not the same as a deadline that has passed.
    """

    available: bool
    reason: str
    backup_id: str | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason

        backup_id = self.backup_id

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
            }
        )
        if backup_id is not UNSET:
            field_dict["backup_id"] = backup_id
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        reason = d.pop("reason")

        backup_id = d.pop("backup_id", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        migration_rollback = cls(
            available=available,
            reason=reason,
            backup_id=backup_id,
            expires_at=expires_at,
        )

        migration_rollback.additional_properties = d
        return migration_rollback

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
