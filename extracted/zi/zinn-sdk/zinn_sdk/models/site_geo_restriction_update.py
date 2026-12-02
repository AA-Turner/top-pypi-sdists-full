from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_geo_restriction_update_mode import SiteGeoRestrictionUpdateMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteGeoRestrictionUpdate")


@_attrs_define
class SiteGeoRestrictionUpdate:
    """The whole intent. `mode` and `countries` are sent together because the same list inverts meaning between the two
    modes.

        Attributes:
            mode (SiteGeoRestrictionUpdateMode):  Example: allow.
            countries (list[str]): ISO-3166 alpha-2. Must name at least one country unless `mode` is `off`; an empty allow-
                list would take the site off the internet worldwide and is refused.
            exempt_search_engines (bool | Unset): Leave verified search-engine crawlers able to reach the site. Defaults to
                `true`: a single-country allow-list otherwise removes the site from search, because Googlebot crawls from US
                addresses. Default: True. Example: True.
    """

    mode: SiteGeoRestrictionUpdateMode
    countries: list[str]
    exempt_search_engines: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        countries = self.countries

        exempt_search_engines = self.exempt_search_engines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "countries": countries,
            }
        )
        if exempt_search_engines is not UNSET:
            field_dict["exempt_search_engines"] = exempt_search_engines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = SiteGeoRestrictionUpdateMode(d.pop("mode"))

        countries = cast(list[str], d.pop("countries"))

        exempt_search_engines = d.pop("exempt_search_engines", UNSET)

        site_geo_restriction_update = cls(
            mode=mode,
            countries=countries,
            exempt_search_engines=exempt_search_engines,
        )

        site_geo_restriction_update.additional_properties = d
        return site_geo_restriction_update

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
