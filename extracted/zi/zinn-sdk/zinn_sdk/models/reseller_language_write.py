from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerLanguageWrite")


@_attrs_define
class ResellerLanguageWrite:
    """
    Attributes:
        locales (list[str] | Unset): Replaces the list your clients may choose from. An empty array returns you to
            offering every language.
        default_locale (str | Unset): Empty returns to the platform default.
        switcher (bool | Unset): Whether the language control renders in your clients' panel.
    """

    locales: list[str] | Unset = UNSET
    default_locale: str | Unset = UNSET
    switcher: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        locales: list[str] | Unset = UNSET
        if not isinstance(self.locales, Unset):
            locales = self.locales

        default_locale = self.default_locale

        switcher = self.switcher

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if locales is not UNSET:
            field_dict["locales"] = locales
        if default_locale is not UNSET:
            field_dict["default_locale"] = default_locale
        if switcher is not UNSET:
            field_dict["switcher"] = switcher

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locales = cast(list[str], d.pop("locales", UNSET))

        default_locale = d.pop("default_locale", UNSET)

        switcher = d.pop("switcher", UNSET)

        reseller_language_write = cls(
            locales=locales,
            default_locale=default_locale,
            switcher=switcher,
        )

        return reseller_language_write
