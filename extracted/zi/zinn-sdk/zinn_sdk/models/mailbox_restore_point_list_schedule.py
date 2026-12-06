from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailboxRestorePointListSchedule")


@_attrs_define
class MailboxRestorePointListSchedule:
    """The mail backup schedule as it runs: a copy every `backup_every_hours` hours, each restorable for
    `recent_kept_hours` hours, and a nightly export restorable for `nightly_kept_days` days.

        Attributes:
            backup_every_hours (int):
            recent_kept_hours (int):
            nightly_kept_days (int):
    """

    backup_every_hours: int
    recent_kept_hours: int
    nightly_kept_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        backup_every_hours = self.backup_every_hours

        recent_kept_hours = self.recent_kept_hours

        nightly_kept_days = self.nightly_kept_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "backup_every_hours": backup_every_hours,
                "recent_kept_hours": recent_kept_hours,
                "nightly_kept_days": nightly_kept_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        backup_every_hours = d.pop("backup_every_hours")

        recent_kept_hours = d.pop("recent_kept_hours")

        nightly_kept_days = d.pop("nightly_kept_days")

        mailbox_restore_point_list_schedule = cls(
            backup_every_hours=backup_every_hours,
            recent_kept_hours=recent_kept_hours,
            nightly_kept_days=nightly_kept_days,
        )

        mailbox_restore_point_list_schedule.additional_properties = d
        return mailbox_restore_point_list_schedule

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
