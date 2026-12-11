from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComposerConsole")


@_attrs_define
class ComposerConsole:
    """
    Attributes:
        console (str): Always `composer`.
        read_commands (list[str]):
        write_commands (list[str]):
    """

    console: str
    read_commands: list[str]
    write_commands: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        console = self.console

        read_commands = self.read_commands

        write_commands = self.write_commands

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "console": console,
                "read_commands": read_commands,
                "write_commands": write_commands,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        console = d.pop("console")

        read_commands = cast(list[str], d.pop("read_commands"))

        write_commands = cast(list[str], d.pop("write_commands"))

        composer_console = cls(
            console=console,
            read_commands=read_commands,
            write_commands=write_commands,
        )

        composer_console.additional_properties = d
        return composer_console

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
