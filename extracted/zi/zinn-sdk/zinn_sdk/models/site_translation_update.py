from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteTranslationUpdate")


@_attrs_define
class SiteTranslationUpdate:
    """
    Attributes:
        served_locales (list[str]): The languages this site publishes. An empty list means none — never "all".
    """

    served_locales: list[str]

    def to_dict(self) -> dict[str, Any]:
        served_locales = self.served_locales

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "served_locales": served_locales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        served_locales = cast(list[str], d.pop("served_locales"))

        site_translation_update = cls(
            served_locales=served_locales,
        )

        return site_translation_update
