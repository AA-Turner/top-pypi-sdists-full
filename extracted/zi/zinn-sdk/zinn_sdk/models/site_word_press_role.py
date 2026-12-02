from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressRole")


@_attrs_define
class SiteWordPressRole:
    """One role a site's WordPress defines.

    Attributes:
        role (str): The machine value — what a client sends. Example: editor.
        name (str): The install's own label for the role — what a client renders. Example: Editor.
    """

    role: str
    name: str

    def to_dict(self) -> dict[str, Any]:
        role = self.role

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "role": role,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        role = d.pop("role")

        name = d.pop("name")

        site_word_press_role = cls(
            role=role,
            name=name,
        )

        return site_word_press_role
