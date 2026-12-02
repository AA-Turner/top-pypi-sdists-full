from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressCliCommandList")


@_attrs_define
class WordPressCliCommandList:
    """Every WP-CLI command the console will run.

    Attributes:
        data (list[str]): Permitted read commands (run at once), space-joined, sorted. Example: ['cache flush', 'plugin
            list', 'theme list'].
        write (list[str]): Commands that change the site, space-joined, sorted (P3-097). They run only with
            `allow_write: true` on `runSiteWordPressCli`; the console asks the customer to confirm first, and each run is
            recorded in the activity log as a write. Example: ['option update', 'plugin activate', 'transient delete'].
    """

    data: list[str]
    write: list[str]

    def to_dict(self) -> dict[str, Any]:
        data = self.data

        write = self.write

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "write": write,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        data = cast(list[str], d.pop("data"))

        write = cast(list[str], d.pop("write"))

        word_press_cli_command_list = cls(
            data=data,
            write=write,
        )

        return word_press_cli_command_list
