from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TaskQueue")


@_attrs_define
class TaskQueue:
    """One Temporal task queue, with the live numbers that say whether work on it is moving.

    Attributes:
        name (str): The Temporal queue name, e.g. `hosting-provisioning`. Example: hosting-bulk.
        purpose (str): Plain description of what runs on it. The names alone do not say which queue carries a customer's
            provision and which carries a nightly backup. Example: Bulk hosting — backups, restores, imports, migrations.
        workflow_pollers (int): Worker processes polling this queue for **workflow** tasks. Zero here with a backlog is
            the failure this screen exists to surface.
        activity_pollers (int): Worker processes polling this queue for **activity** tasks.
        backlog (int): Approximate tasks **waiting**. Excludes tasks already dispatched to a worker and running, so a
            saturated queue with nothing queued behind it reads `0`.
        backlog_age_seconds (float): Age of the oldest waiting task. The honest measure of "how late is this queue" — a
            small backlog that never drains is worse than a large one that does.
        add_rate (float): Tasks added per second, averaged by Temporal over a recent window.
        dispatch_rate (float): Tasks dispatched per second. Persistently below `add_rate` means the queue is falling
            behind and the backlog is growing.
    """

    name: str
    purpose: str
    workflow_pollers: int
    activity_pollers: int
    backlog: int
    backlog_age_seconds: float
    add_rate: float
    dispatch_rate: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        purpose = self.purpose

        workflow_pollers = self.workflow_pollers

        activity_pollers = self.activity_pollers

        backlog = self.backlog

        backlog_age_seconds = self.backlog_age_seconds

        add_rate = self.add_rate

        dispatch_rate = self.dispatch_rate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "purpose": purpose,
                "workflow_pollers": workflow_pollers,
                "activity_pollers": activity_pollers,
                "backlog": backlog,
                "backlog_age_seconds": backlog_age_seconds,
                "add_rate": add_rate,
                "dispatch_rate": dispatch_rate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        purpose = d.pop("purpose")

        workflow_pollers = d.pop("workflow_pollers")

        activity_pollers = d.pop("activity_pollers")

        backlog = d.pop("backlog")

        backlog_age_seconds = d.pop("backlog_age_seconds")

        add_rate = d.pop("add_rate")

        dispatch_rate = d.pop("dispatch_rate")

        task_queue = cls(
            name=name,
            purpose=purpose,
            workflow_pollers=workflow_pollers,
            activity_pollers=activity_pollers,
            backlog=backlog,
            backlog_age_seconds=backlog_age_seconds,
            add_rate=add_rate,
            dispatch_rate=dispatch_rate,
        )

        task_queue.additional_properties = d
        return task_queue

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
