from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteBackgroundWorker")


@_attrs_define
class SiteBackgroundWorker:
    """
    Attributes:
        id (str): The scheduled-task id of this worker.
        queue (str):
        enabled (bool):
        schedule (str):
        paused_reason (str):
    """

    id: str
    queue: str
    enabled: bool
    schedule: str
    paused_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        queue = self.queue

        enabled = self.enabled

        schedule = self.schedule

        paused_reason = self.paused_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "queue": queue,
                "enabled": enabled,
                "schedule": schedule,
                "paused_reason": paused_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        queue = d.pop("queue")

        enabled = d.pop("enabled")

        schedule = d.pop("schedule")

        paused_reason = d.pop("paused_reason")

        site_background_worker = cls(
            id=id,
            queue=queue,
            enabled=enabled,
            schedule=schedule,
            paused_reason=paused_reason,
        )

        site_background_worker.additional_properties = d
        return site_background_worker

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
