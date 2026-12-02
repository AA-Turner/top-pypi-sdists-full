from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.surface_delivery_rule import SurfaceDeliveryRule
from ..types import UNSET, Unset

T = TypeVar("T", bound="SurfaceDelivery")


@_attrs_define
class SurfaceDelivery:
    """What reads one surface's translations, and how it decides a locale is ready.

    Attributes:
        surface (str):  Example: page.
        consumer (None | str): What consumes the rows. `null` with `rule: no_consumer` is a FINDING, not missing data:
            nothing reads this surface, so its translations reach nobody however green its tally. `null` with `rule:
            derived` is NOT a finding — see `derived_from`. Example: content/site/i18n/<locale>/{pages,posts,legal}.json.
        rule (SurfaceDeliveryRule): `per_string` — every finished row is served, the fallback is per key.
            `per_locale_threshold` — all of a locale's rows or none, on the renderer's own bar (a locale below it ships a
            mostly-English file, which is worse than an honest fallback, #899). `no_consumer` — nothing reads them, and the
            reader is missing something. `derived` — nothing reads THESE rows and the reader is served anyway, because the
            surface's user-visible text is carried by the surface named in `derived_from`; such a surface is excluded from
            both sides of `served_pct` rather than promoted into it.
        note (str):
        derived_from (None | str | Unset): Set only when `rule` is `derived`: the surface whose rows carry this one's
            user-visible text. Always `null` otherwise. Example: page.
    """

    surface: str
    consumer: None | str
    rule: SurfaceDeliveryRule
    note: str
    derived_from: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        surface = self.surface

        consumer: None | str
        consumer = self.consumer

        rule = self.rule.value

        note = self.note

        derived_from: None | str | Unset
        if isinstance(self.derived_from, Unset):
            derived_from = UNSET
        else:
            derived_from = self.derived_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "surface": surface,
                "consumer": consumer,
                "rule": rule,
                "note": note,
            }
        )
        if derived_from is not UNSET:
            field_dict["derived_from"] = derived_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        surface = d.pop("surface")

        def _parse_consumer(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        consumer = _parse_consumer(d.pop("consumer"))

        rule = SurfaceDeliveryRule(d.pop("rule"))

        note = d.pop("note")

        def _parse_derived_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        derived_from = _parse_derived_from(d.pop("derived_from", UNSET))

        surface_delivery = cls(
            surface=surface,
            consumer=consumer,
            rule=rule,
            note=note,
            derived_from=derived_from,
        )

        surface_delivery.additional_properties = d
        return surface_delivery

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
