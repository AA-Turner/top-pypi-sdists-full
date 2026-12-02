from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetComputeServerInstallMediaBody")


@_attrs_define
class SetComputeServerInstallMediaBody:
    """
    Attributes:
        media_id (None | str):
        confirm (str | Unset): The server's name, typed exactly. Required when mounting.
    """

    media_id: None | str
    confirm: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        media_id: None | str
        media_id = self.media_id

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "media_id": media_id,
            }
        )
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_media_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        media_id = _parse_media_id(d.pop("media_id"))

        confirm = d.pop("confirm", UNSET)

        set_compute_server_install_media_body = cls(
            media_id=media_id,
            confirm=confirm,
        )

        return set_compute_server_install_media_body
