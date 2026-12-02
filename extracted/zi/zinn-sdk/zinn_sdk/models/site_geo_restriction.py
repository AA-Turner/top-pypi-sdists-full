from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_geo_restriction_mode import SiteGeoRestrictionMode

if TYPE_CHECKING:
    from ..models.geo_restriction_layer import GeoRestrictionLayer


T = TypeVar("T", bound="SiteGeoRestriction")


@_attrs_define
class SiteGeoRestriction:
    """
    Attributes:
        mode (SiteGeoRestrictionMode): `allow` admits **only** the listed countries and refuses everywhere else; `block`
            refuses the listed ones and serves everywhere else; `off` is no rule at all. Example: allow.
        countries (list[str]): ISO-3166 alpha-2, upper-case. Empty when `mode` is `off`.
        exempt_search_engines (bool): Whether verified search-engine crawlers were asked to bypass the rule. Example:
            True.
        search_engines_exempt_at_edge (bool): Whether that exemption is actually **in force**, which is not the same as
            whether it was requested — only a provider that verifies a crawler by forward/reverse DNS can carry it. `false`
            while `exempt_search_engines` is `true` means this site's provider cannot honour it and search crawlers are
            subject to the country rule. Example: True.
        edge (GeoRestrictionLayer): What ONE enforcement layer can do, and what it is doing right now. Four fields
            rather than one flag because "this provider cannot do it" and "it failed this morning" need different actions
            from the customer and would otherwise render identically.
        origin (GeoRestrictionLayer): What ONE enforcement layer can do, and what it is doing right now. Four fields
            rather than one flag because "this provider cannot do it" and "it failed this morning" need different actions
            from the customer and would otherwise render identically.
    """

    mode: SiteGeoRestrictionMode
    countries: list[str]
    exempt_search_engines: bool
    search_engines_exempt_at_edge: bool
    edge: GeoRestrictionLayer
    origin: GeoRestrictionLayer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        countries = self.countries

        exempt_search_engines = self.exempt_search_engines

        search_engines_exempt_at_edge = self.search_engines_exempt_at_edge

        edge = self.edge.to_dict()

        origin = self.origin.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "countries": countries,
                "exempt_search_engines": exempt_search_engines,
                "search_engines_exempt_at_edge": search_engines_exempt_at_edge,
                "edge": edge,
                "origin": origin,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_restriction_layer import GeoRestrictionLayer  # noqa: PLC0415

        d = dict(src_dict)
        mode = SiteGeoRestrictionMode(d.pop("mode"))

        countries = cast(list[str], d.pop("countries"))

        exempt_search_engines = d.pop("exempt_search_engines")

        search_engines_exempt_at_edge = d.pop("search_engines_exempt_at_edge")

        edge = GeoRestrictionLayer.from_dict(d.pop("edge"))

        origin = GeoRestrictionLayer.from_dict(d.pop("origin"))

        site_geo_restriction = cls(
            mode=mode,
            countries=countries,
            exempt_search_engines=exempt_search_engines,
            search_engines_exempt_at_edge=search_engines_exempt_at_edge,
            edge=edge,
            origin=origin,
        )

        site_geo_restriction.additional_properties = d
        return site_geo_restriction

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
