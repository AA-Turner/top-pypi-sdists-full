from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CommandInput")


@_attrs_define
class CommandInput:
    """Runs a command with bash in `/mnt`, without network.

    Attributes:
        command (str):
        id (str | Unset): A command's name, its caller's to choose, unique within its session.
        timeout_ms (int | Unset): Killed past it, with everything it started. Default 120000 (2 minutes).
    """

    command: str
    id: str | Unset = UNSET
    timeout_ms: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        command = self.command

        id = self.id

        timeout_ms = self.timeout_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "command": command,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if timeout_ms is not UNSET:
            field_dict["timeoutMs"] = timeout_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        command = d.pop("command")

        id = d.pop("id", UNSET)

        timeout_ms = d.pop("timeoutMs", UNSET)

        command_input = cls(
            command=command,
            id=id,
            timeout_ms=timeout_ms,
        )

        command_input.additional_properties = d
        return command_input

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
