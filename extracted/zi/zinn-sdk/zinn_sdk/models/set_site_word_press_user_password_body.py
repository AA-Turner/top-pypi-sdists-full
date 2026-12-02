from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteWordPressUserPasswordBody")


@_attrs_define
class SetSiteWordPressUserPasswordBody:
    """
    Attributes:
        password (str): The new password. Write-only: it appears in no response, no log line and no error body.
    """

    password: str

    def to_dict(self) -> dict[str, Any]:
        password = self.password

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "password": password,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        password = d.pop("password")

        set_site_word_press_user_password_body = cls(
            password=password,
        )

        return set_site_word_press_user_password_body
