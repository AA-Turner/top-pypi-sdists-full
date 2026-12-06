from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_geo_restriction_mode import SiteGeoRestrictionMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.geo_restriction_layer import GeoRestrictionLayer
    from ..models.site_geo_restriction_apply import SiteGeoRestrictionApply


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
        combined (bool): `true` when `mode` and `countries` are the rule this site's layers enforce together rather than
            the saved one: the site had two country settings (the older protection card's list and this rule) that said
            different things. A visitor passes only if every layer admits them, so the two are shown as the one rule that
            admits exactly the same visitors; the next save writes it to every layer. Example: False.
        apply (None | SiteGeoRestrictionApply | Unset): Where the newest save has got to; `null` when the rule was never
            saved through the apply job.
    """

    mode: SiteGeoRestrictionMode
    countries: list[str]
    exempt_search_engines: bool
    search_engines_exempt_at_edge: bool
    edge: GeoRestrictionLayer
    origin: GeoRestrictionLayer
    combined: bool
    apply: None | SiteGeoRestrictionApply | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_geo_restriction_apply import SiteGeoRestrictionApply  # noqa: PLC0415

        mode = self.mode.value

        countries = self.countries

        exempt_search_engines = self.exempt_search_engines

        search_engines_exempt_at_edge = self.search_engines_exempt_at_edge

        edge = self.edge.to_dict()

        origin = self.origin.to_dict()

        combined = self.combined

        apply: dict[str, Any] | None | Unset
        if isinstance(self.apply, Unset):
            apply = UNSET
        elif isinstance(self.apply, SiteGeoRestrictionApply):
            apply = self.apply.to_dict()
        else:
            apply = self.apply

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
                "combined": combined,
            }
        )
        if apply is not UNSET:
            field_dict["apply"] = apply

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_restriction_layer import GeoRestrictionLayer  # noqa: PLC0415
        from ..models.site_geo_restriction_apply import SiteGeoRestrictionApply  # noqa: PLC0415

        d = dict(src_dict)
        mode = SiteGeoRestrictionMode(d.pop("mode"))

        countries = cast(list[str], d.pop("countries"))

        exempt_search_engines = d.pop("exempt_search_engines")

        search_engines_exempt_at_edge = d.pop("search_engines_exempt_at_edge")

        edge = GeoRestrictionLayer.from_dict(d.pop("edge"))

        origin = GeoRestrictionLayer.from_dict(d.pop("origin"))

        combined = d.pop("combined")

        def _parse_apply(data: object) -> None | SiteGeoRestrictionApply | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                apply_type_1 = SiteGeoRestrictionApply.from_dict(data)

                return apply_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteGeoRestrictionApply | Unset, data)

        apply = _parse_apply(d.pop("apply", UNSET))

        site_geo_restriction = cls(
            mode=mode,
            countries=countries,
            exempt_search_engines=exempt_search_engines,
            search_engines_exempt_at_edge=search_engines_exempt_at_edge,
            edge=edge,
            origin=origin,
            combined=combined,
            apply=apply,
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
