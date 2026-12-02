from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteWordPressSettingBody")


@_attrs_define
class SetSiteWordPressSettingBody:
    """
    Attributes:
        option (str): The option name, as `getSiteWordPressSettings` reports it. An option the vendor does not publish
            is refused. Example: blogname.
        value (str): The new value. May be empty — clearing a tagline is a legitimate edit, not a mistake to guess at.
            Example: Example Shop.
    """

    option: str
    value: str

    def to_dict(self) -> dict[str, Any]:
        option = self.option

        value = self.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "option": option,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        option = d.pop("option")

        value = d.pop("value")

        set_site_word_press_setting_body = cls(
            option=option,
            value=value,
        )

        return set_site_word_press_setting_body
