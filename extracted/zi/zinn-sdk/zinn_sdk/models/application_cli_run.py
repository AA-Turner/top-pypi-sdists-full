from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ApplicationCliRun")


@_attrs_define
class ApplicationCliRun:
    """One console run. The output is the tail (the last 60,000 characters).

    Attributes:
        application (str):
        console (str):
        argv (list[str]):
        write (bool):
        exit_code (int):
        output (str):
        truncated (bool):
    """

    application: str
    console: str
    argv: list[str]
    write: bool
    exit_code: int
    output: str
    truncated: bool

    def to_dict(self) -> dict[str, Any]:
        application = self.application

        console = self.console

        argv = self.argv

        write = self.write

        exit_code = self.exit_code

        output = self.output

        truncated = self.truncated

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "application": application,
                "console": console,
                "argv": argv,
                "write": write,
                "exit_code": exit_code,
                "output": output,
                "truncated": truncated,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        application = d.pop("application")

        console = d.pop("console")

        argv = cast(list[str], d.pop("argv"))

        write = d.pop("write")

        exit_code = d.pop("exit_code")

        output = d.pop("output")

        truncated = d.pop("truncated")

        application_cli_run = cls(
            application=application,
            console=console,
            argv=argv,
            write=write,
            exit_code=exit_code,
            output=output,
            truncated=truncated,
        )

        return application_cli_run
