from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_app_update_processes_item_kind import ContainerAppUpdateProcessesItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerAppUpdateProcessesItem")


@_attrs_define
class ContainerAppUpdateProcessesItem:
    """
    Attributes:
        name (str): Unique per app; `web` is the app itself and is not allowed.
        kind (ContainerAppUpdateProcessesItemKind):
        command (str): Run with `/bin/sh -c` in the app's own image.
        schedule (str | Unset): Cron only: five fields in UTC (`*/15 * * * *`) or `@hourly`, `@daily`, `@weekly`,
            `@monthly`, `@yearly`.
    """

    name: str
    kind: ContainerAppUpdateProcessesItemKind
    command: str
    schedule: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind.value

        command = self.command

        schedule = self.schedule

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "kind": kind,
                "command": command,
            }
        )
        if schedule is not UNSET:
            field_dict["schedule"] = schedule

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        kind = ContainerAppUpdateProcessesItemKind(d.pop("kind"))

        command = d.pop("command")

        schedule = d.pop("schedule", UNSET)

        container_app_update_processes_item = cls(
            name=name,
            kind=kind,
            command=command,
            schedule=schedule,
        )

        container_app_update_processes_item.additional_properties = d
        return container_app_update_processes_item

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
