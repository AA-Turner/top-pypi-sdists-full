from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerScheduledTask")


@_attrs_define
class ComputeServerScheduledTask:
    """One line of the server login user's crontab.

    Attributes:
        id (str): Derived from the line (16 hex characters); changes when the line does.
        schedule (str): The five cron fields, e.g. `*/15 * * * *`.
        command (str):
        enabled (bool): False while the task is paused.
    """

    id: str
    schedule: str
    command: str
    enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        schedule = self.schedule

        command = self.command

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "schedule": schedule,
                "command": command,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        schedule = d.pop("schedule")

        command = d.pop("command")

        enabled = d.pop("enabled")

        compute_server_scheduled_task = cls(
            id=id,
            schedule=schedule,
            command=command,
            enabled=enabled,
        )

        compute_server_scheduled_task.additional_properties = d
        return compute_server_scheduled_task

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
