from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="OpenComputeServerTerminalBody")


@_attrs_define
class OpenComputeServerTerminalBody:
    """
    Attributes:
        username (str | Unset): The login name. `""` means `root`.
    """

    username: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        username = self.username

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if username is not UNSET:
            field_dict["username"] = username

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        username = d.pop("username", UNSET)

        open_compute_server_terminal_body = cls(
            username=username,
        )

        return open_compute_server_terminal_body
