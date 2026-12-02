from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.surface_delivery import SurfaceDelivery


T = TypeVar("T", bound="TranslationDeliverySummary")


@_attrs_define
class TranslationDeliverySummary:
    """The two figures the console must show side by side and must never merge: what the engine has translated, and what a
    reader is served.

        Attributes:
            total (int): Every row the store holds, `derived` surfaces included. Deliberately NOT the denominator of the two
                percentages — see `served_pct`.
            translated (int): Rows the engine has produced and stored (`up_to_date`).
            served (int): Rows a reader is actually given, per each surface's delivery rule.
            translated_pct (float):
            served_pct (float): Over the SAME denominator as `translated_pct`, so the gap between them reads as a gap rather
                than as two unrelated ratios. That denominator EXCLUDES `derived` surfaces on both sides: their words are
                already counted under the surface that carries them, and counting the second copy as undelivered is what made
                this screen report the KB and the breadcrumbs as untranslated while both were live in 58 languages.
            surfaces_with_no_consumer (list[str]): Named rather than counted — "3 surfaces are unread" is not actionable.
            surfaces_localized_elsewhere (list[str]): Surfaces with `rule: derived`. NOT a finding — the reader sees this
                text in their own language, via another surface. Reported apart from `surfaces_with_no_consumer` so a genuine
                finding is not buried among permanent false alarms.
            surfaces (list[SurfaceDelivery]):
    """

    total: int
    translated: int
    served: int
    translated_pct: float
    served_pct: float
    surfaces_with_no_consumer: list[str]
    surfaces_localized_elsewhere: list[str]
    surfaces: list[SurfaceDelivery]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        translated = self.translated

        served = self.served

        translated_pct = self.translated_pct

        served_pct = self.served_pct

        surfaces_with_no_consumer = self.surfaces_with_no_consumer

        surfaces_localized_elsewhere = self.surfaces_localized_elsewhere

        surfaces = []
        for surfaces_item_data in self.surfaces:
            surfaces_item = surfaces_item_data.to_dict()
            surfaces.append(surfaces_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "translated": translated,
                "served": served,
                "translated_pct": translated_pct,
                "served_pct": served_pct,
                "surfaces_with_no_consumer": surfaces_with_no_consumer,
                "surfaces_localized_elsewhere": surfaces_localized_elsewhere,
                "surfaces": surfaces,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.surface_delivery import SurfaceDelivery  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        translated = d.pop("translated")

        served = d.pop("served")

        translated_pct = d.pop("translated_pct")

        served_pct = d.pop("served_pct")

        surfaces_with_no_consumer = cast(list[str], d.pop("surfaces_with_no_consumer"))

        surfaces_localized_elsewhere = cast(list[str], d.pop("surfaces_localized_elsewhere"))

        surfaces = []
        _surfaces = d.pop("surfaces")
        for surfaces_item_data in _surfaces:
            surfaces_item = SurfaceDelivery.from_dict(surfaces_item_data)

            surfaces.append(surfaces_item)

        translation_delivery_summary = cls(
            total=total,
            translated=translated,
            served=served,
            translated_pct=translated_pct,
            served_pct=served_pct,
            surfaces_with_no_consumer=surfaces_with_no_consumer,
            surfaces_localized_elsewhere=surfaces_localized_elsewhere,
            surfaces=surfaces,
        )

        translation_delivery_summary.additional_properties = d
        return translation_delivery_summary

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
