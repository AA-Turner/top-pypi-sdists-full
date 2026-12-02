from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressAdmin")


@_attrs_define
class WordPressAdmin:
    """One WordPress administrator. ⛔ **No password field, in either direction.** WordPress stores a hash; there is nothing
    to reveal.

        Attributes:
            id (str):
            login (str):
            display_name (str):
            email (str):
    """

    id: str
    login: str
    display_name: str
    email: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        login = self.login

        display_name = self.display_name

        email = self.email

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "login": login,
                "display_name": display_name,
                "email": email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        login = d.pop("login")

        display_name = d.pop("display_name")

        email = d.pop("email")

        word_press_admin = cls(
            id=id,
            login=login,
            display_name=display_name,
            email=email,
        )

        return word_press_admin
