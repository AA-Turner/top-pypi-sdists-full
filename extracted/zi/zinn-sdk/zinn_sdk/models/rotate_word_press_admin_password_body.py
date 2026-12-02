from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="RotateWordPressAdminPasswordBody")


@_attrs_define
class RotateWordPressAdminPasswordBody:
    """
    Attributes:
        user_id (str): The WordPress user id, from `getWordPressSiteCredentials`.
    """

    user_id: str

    def to_dict(self) -> dict[str, Any]:
        user_id = self.user_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "user_id": user_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_id = d.pop("user_id")

        rotate_word_press_admin_password_body = cls(
            user_id=user_id,
        )

        return rotate_word_press_admin_password_body
