from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeServerDaemonCreate")


@_attrs_define
class ComputeServerDaemonCreate:
    """
    Attributes:
        name (str): 1 to 60 letters, digits, spaces, dots, colons, dashes or underscores.
        command (str): One line, run with the login user's shell.
        directory (str | Unset): A folder inside the login user's home (relative or absolute); empty = home.
        processes (int | Unset):  Default: 1.
    """

    name: str
    command: str
    directory: str | Unset = UNSET
    processes: int | Unset = 1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        command = self.command

        directory = self.directory

        processes = self.processes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "command": command,
            }
        )
        if directory is not UNSET:
            field_dict["directory"] = directory
        if processes is not UNSET:
            field_dict["processes"] = processes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        command = d.pop("command")

        directory = d.pop("directory", UNSET)

        processes = d.pop("processes", UNSET)

        compute_server_daemon_create = cls(
            name=name,
            command=command,
            directory=directory,
            processes=processes,
        )

        compute_server_daemon_create.additional_properties = d
        return compute_server_daemon_create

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
