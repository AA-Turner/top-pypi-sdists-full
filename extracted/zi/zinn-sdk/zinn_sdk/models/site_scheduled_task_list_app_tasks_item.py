from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteScheduledTaskListAppTasksItem")


@_attrs_define
class SiteScheduledTaskListAppTasksItem:
    """
    Attributes:
        schedule (str):  Example: */5 * * * *.
    """

    schedule: str

    def to_dict(self) -> dict[str, Any]:
        schedule = self.schedule

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "schedule": schedule,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        schedule = d.pop("schedule")

        site_scheduled_task_list_app_tasks_item = cls(
            schedule=schedule,
        )

        return site_scheduled_task_list_app_tasks_item
