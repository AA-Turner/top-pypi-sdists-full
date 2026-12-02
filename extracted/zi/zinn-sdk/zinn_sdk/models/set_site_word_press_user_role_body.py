from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteWordPressUserRoleBody")


@_attrs_define
class SetSiteWordPressUserRoleBody:
    """
    Attributes:
        role (str): The role the account should hold, from `listSiteWordPressRoles`. Example: administrator.
    """

    role: str

    def to_dict(self) -> dict[str, Any]:
        role = self.role

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "role": role,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        role = d.pop("role")

        set_site_word_press_user_role_body = cls(
            role=role,
        )

        return set_site_word_press_user_role_body
