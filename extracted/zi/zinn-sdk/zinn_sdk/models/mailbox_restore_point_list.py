from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.mailbox_restore_point import MailboxRestorePoint
    from ..models.mailbox_restore_point_list_schedule import MailboxRestorePointListSchedule


T = TypeVar("T", bound="MailboxRestorePointList")


@_attrs_define
class MailboxRestorePointList:
    """
    Attributes:
        results (list[MailboxRestorePoint]):
        schedule (MailboxRestorePointListSchedule): The mail backup schedule as it runs: a copy every
            `backup_every_hours` hours, each restorable for `recent_kept_hours` hours, and a nightly export restorable for
            `nightly_kept_days` days.
    """

    results: list[MailboxRestorePoint]
    schedule: MailboxRestorePointListSchedule
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        schedule = self.schedule.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "results": results,
                "schedule": schedule,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mailbox_restore_point import MailboxRestorePoint  # noqa: PLC0415
        from ..models.mailbox_restore_point_list_schedule import MailboxRestorePointListSchedule  # noqa: PLC0415

        d = dict(src_dict)
        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = MailboxRestorePoint.from_dict(results_item_data)

            results.append(results_item)

        schedule = MailboxRestorePointListSchedule.from_dict(d.pop("schedule"))

        mailbox_restore_point_list = cls(
            results=results,
            schedule=schedule,
        )

        mailbox_restore_point_list.additional_properties = d
        return mailbox_restore_point_list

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
