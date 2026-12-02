from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="WordPressSetWrite")


@_attrs_define
class WordPressSetWrite:
    """
    Attributes:
        org_id (UUID | Unset):
        name (str | Unset):
        plugins (list[str] | Unset):
        theme (str | Unset):
        is_default (bool | Unset): Use this set on every new WordPress site of its org. `true` clears the flag on the
            org's previous default set in the same write. A plugin on the blocklist is refused when a set is saved (`422`,
            `refusal.pluginGuard.blocked`).
    """

    org_id: UUID | Unset = UNSET
    name: str | Unset = UNSET
    plugins: list[str] | Unset = UNSET
    theme: str | Unset = UNSET
    is_default: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        name = self.name

        plugins: list[str] | Unset = UNSET
        if not isinstance(self.plugins, Unset):
            plugins = self.plugins

        theme = self.theme

        is_default = self.is_default

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if name is not UNSET:
            field_dict["name"] = name
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if theme is not UNSET:
            field_dict["theme"] = theme
        if is_default is not UNSET:
            field_dict["is_default"] = is_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        name = d.pop("name", UNSET)

        plugins = cast(list[str], d.pop("plugins", UNSET))

        theme = d.pop("theme", UNSET)

        is_default = d.pop("is_default", UNSET)

        word_press_set_write = cls(
            org_id=org_id,
            name=name,
            plugins=plugins,
            theme=theme,
            is_default=is_default,
        )

        return word_press_set_write
