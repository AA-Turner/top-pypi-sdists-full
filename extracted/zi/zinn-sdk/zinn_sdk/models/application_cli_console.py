from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ApplicationCliConsole")


@_attrs_define
class ApplicationCliConsole:
    """The console an own-fleet application ships, and what the panel runs in it.

    Attributes:
        application (str):
        label (str):
        console (str): The console script, relative to the document root.
        read_commands (list[str]):
        write_commands (list[str]): Commands that change the site; they run only with allow_write.
    """

    application: str
    label: str
    console: str
    read_commands: list[str]
    write_commands: list[str]

    def to_dict(self) -> dict[str, Any]:
        application = self.application

        label = self.label

        console = self.console

        read_commands = self.read_commands

        write_commands = self.write_commands

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "application": application,
                "label": label,
                "console": console,
                "read_commands": read_commands,
                "write_commands": write_commands,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        application = d.pop("application")

        label = d.pop("label")

        console = d.pop("console")

        read_commands = cast(list[str], d.pop("read_commands"))

        write_commands = cast(list[str], d.pop("write_commands"))

        application_cli_console = cls(
            application=application,
            label=label,
            console=console,
            read_commands=read_commands,
            write_commands=write_commands,
        )

        return application_cli_console
