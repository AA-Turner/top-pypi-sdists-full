from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RunSiteApplicationCliBody")


@_attrs_define
class RunSiteApplicationCliBody:
    """
    Attributes:
        command (str): The line, with or without the console's own name first.
        allow_write (bool | Unset): Confirms a command that changes the site. Default: False.
    """

    command: str
    allow_write: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        command = self.command

        allow_write = self.allow_write

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "command": command,
            }
        )
        if allow_write is not UNSET:
            field_dict["allow_write"] = allow_write

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        command = d.pop("command")

        allow_write = d.pop("allow_write", UNSET)

        run_site_application_cli_body = cls(
            command=command,
            allow_write=allow_write,
        )

        return run_site_application_cli_body
