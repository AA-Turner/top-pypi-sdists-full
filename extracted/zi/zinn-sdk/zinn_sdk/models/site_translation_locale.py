from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteTranslationLocale")


@_attrs_define
class SiteTranslationLocale:
    """
    Attributes:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        name (str): The language's own name for itself, for the switcher.
        translated (int): Strings finished in this locale.
        total (int): Strings that exist for this site, translated or not.
        served (bool): Whether the customer publishes this language to visitors. ⛔ Independent of `translated`: every
            language is translated, and a locale nobody enabled renders no URL. See the operation description.
    """

    locale: str
    name: str
    translated: int
    total: int
    served: bool

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        name = self.name

        translated = self.translated

        total = self.total

        served = self.served

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "locale": locale,
                "name": name,
                "translated": translated,
                "total": total,
                "served": served,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locale = d.pop("locale")

        name = d.pop("name")

        translated = d.pop("translated")

        total = d.pop("total")

        served = d.pop("served")

        site_translation_locale = cls(
            locale=locale,
            name=name,
            translated=translated,
            total=total,
            served=served,
        )

        return site_translation_locale
