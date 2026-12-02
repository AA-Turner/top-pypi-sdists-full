from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartSmartUpdateRequest")


@_attrs_define
class StartSmartUpdateRequest:
    """
    Attributes:
        plugins (list[str] | Unset): Plugin slugs to update; omitted = every plugin with an update.
        themes (list[str] | Unset): Theme slugs to update; omitted = every theme with an update.
    """

    plugins: list[str] | Unset = UNSET
    themes: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plugins: list[str] | Unset = UNSET
        if not isinstance(self.plugins, Unset):
            plugins = self.plugins

        themes: list[str] | Unset = UNSET
        if not isinstance(self.themes, Unset):
            themes = self.themes

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if themes is not UNSET:
            field_dict["themes"] = themes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plugins = cast(list[str], d.pop("plugins", UNSET))

        themes = cast(list[str], d.pop("themes", UNSET))

        start_smart_update_request = cls(
            plugins=plugins,
            themes=themes,
        )

        return start_smart_update_request
