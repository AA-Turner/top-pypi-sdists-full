from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetComputeServerRescueBody")


@_attrs_define
class SetComputeServerRescueBody:
    """
    Attributes:
        enabled (bool):
        confirm (str | Unset): The server's name, typed exactly. Required when `enabled` is true.
    """

    enabled: bool
    confirm: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        confirm = d.pop("confirm", UNSET)

        set_compute_server_rescue_body = cls(
            enabled=enabled,
            confirm=confirm,
        )

        return set_compute_server_rescue_body
