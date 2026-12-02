from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteBlockedCountriesBody")


@_attrs_define
class SetSiteBlockedCountriesBody:
    """
    Attributes:
        countries (list[str]): The whole rule, as two-letter ISO 3166-1 alpha-2 codes. An empty array clears the
            restriction entirely. Example: ['CN', 'RU'].
        allow_only (bool | Unset): `false` blocks the listed countries. `true` makes the list an **allow**-list — only
            those countries reach the site, and everyone else is blocked. Default: False. Example: False.
    """

    countries: list[str]
    allow_only: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        countries = self.countries

        allow_only = self.allow_only

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "countries": countries,
            }
        )
        if allow_only is not UNSET:
            field_dict["allow_only"] = allow_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        countries = cast(list[str], d.pop("countries"))

        allow_only = d.pop("allow_only", UNSET)

        set_site_blocked_countries_body = cls(
            countries=countries,
            allow_only=allow_only,
        )

        return set_site_blocked_countries_body
