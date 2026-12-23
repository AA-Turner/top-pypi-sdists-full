from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RequestConnectedServerPanelMoveBody")


@_attrs_define
class RequestConnectedServerPanelMoveBody:
    """
    Attributes:
        confirm (bool | Unset):  Default: False.
    """

    confirm: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm = d.pop("confirm", UNSET)

        request_connected_server_panel_move_body = cls(
            confirm=confirm,
        )

        return request_connected_server_panel_move_body
