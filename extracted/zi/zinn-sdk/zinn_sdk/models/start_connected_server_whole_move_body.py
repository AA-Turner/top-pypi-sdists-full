from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartConnectedServerWholeMoveBody")


@_attrs_define
class StartConnectedServerWholeMoveBody:
    """
    Attributes:
        target_server_id (UUID):
        include_mail (bool | Unset): Mailboxes are not moved yet; `true` is refused with `panel_move_mail_not_moved`.
            Default: False.
        confirm (bool | Unset):  Default: False.
    """

    target_server_id: UUID
    include_mail: bool | Unset = False
    confirm: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        target_server_id = str(self.target_server_id)

        include_mail = self.include_mail

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "target_server_id": target_server_id,
            }
        )
        if include_mail is not UNSET:
            field_dict["include_mail"] = include_mail
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_server_id = UUID(d.pop("target_server_id"))

        include_mail = d.pop("include_mail", UNSET)

        confirm = d.pop("confirm", UNSET)

        start_connected_server_whole_move_body = cls(
            target_server_id=target_server_id,
            include_mail=include_mail,
            confirm=confirm,
        )

        return start_connected_server_whole_move_body
