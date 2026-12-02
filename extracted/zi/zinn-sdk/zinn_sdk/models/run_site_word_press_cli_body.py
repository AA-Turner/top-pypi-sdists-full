from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RunSiteWordPressCliBody")


@_attrs_define
class RunSiteWordPressCliBody:
    """
    Attributes:
        command (str): The WP-CLI command, with or without a leading `wp`. Example: plugin list --format=json.
        allow_write (bool | Unset): Permit the write tier (plugin/theme install and update by WordPress.org slug,
            activate/deactivate, option update, cache flush, rewrite flush, search-replace…). `eval`, `db query`, `config`,
            credential commands, `--user_pass` and `--zip` are refused at every tier. Default: False.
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

        run_site_word_press_cli_body = cls(
            command=command,
            allow_write=allow_write,
        )

        return run_site_word_press_cli_body
