from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerDaemon")


@_attrs_define
class ComputeServerDaemon:
    """
    Attributes:
        id (str): Derived from the name (12 hex characters).
        name (str):
        command (str):
        directory (str): The folder the command runs in, inside the login user's home.
        processes (int): How many copies are kept running.
        running (int): How many copies are running now.
    """

    id: str
    name: str
    command: str
    directory: str
    processes: int
    running: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        command = self.command

        directory = self.directory

        processes = self.processes

        running = self.running

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "command": command,
                "directory": directory,
                "processes": processes,
                "running": running,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        command = d.pop("command")

        directory = d.pop("directory")

        processes = d.pop("processes")

        running = d.pop("running")

        compute_server_daemon = cls(
            id=id,
            name=name,
            command=command,
            directory=directory,
            processes=processes,
            running=running,
        )

        compute_server_daemon.additional_properties = d
        return compute_server_daemon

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
