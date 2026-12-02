from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressRotatedPassword")


@_attrs_define
class WordPressRotatedPassword:
    """⛔⛔ **Shown once, stored nowhere** — not in the snapshot, not in the audit record's metadata, not in a log line. The
    audit record says a rotation happened and never what to.

        Attributes:
            user_id (str):
            login (str):
            password (str):
    """

    user_id: str
    login: str
    password: str

    def to_dict(self) -> dict[str, Any]:
        user_id = self.user_id

        login = self.login

        password = self.password

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "user_id": user_id,
                "login": login,
                "password": password,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_id = d.pop("user_id")

        login = d.pop("login")

        password = d.pop("password")

        word_press_rotated_password = cls(
            user_id=user_id,
            login=login,
            password=password,
        )

        return word_press_rotated_password
