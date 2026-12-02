from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.coverage_counts import CoverageCounts


T = TypeVar("T", bound="TranslationMatrixCell")


@_attrs_define
class TranslationMatrixCell:
    """One `(locale, surface)` cell, with both what the engine holds and what a reader is served.

    Attributes:
        locale (str):  Example: de.
        surface (str):  Example: page.
        counts (CoverageCounts): A tally of locales by translation status for one (surface, locale) group. Every status
            of `TranslationStatus` appears, always — the engine derives this from `StatusCounts.as_payload()` rather than
            enumerating keys per call site.
        served (int): Rows a VISITOR is actually served. **Not** `counts.up_to_date`, and the difference is the point:
            `up_to_date` means the engine produced a translation, never that anything reads it. On 2026-08-05 the `page`
            surface held 449,103 `up_to_date` rows and served **zero**, while the dashboard reported ~99% complete. See
            `SurfaceDelivery.rule` for how each surface decides.
    """

    locale: str
    surface: str
    counts: CoverageCounts
    served: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        surface = self.surface

        counts = self.counts.to_dict()

        served = self.served

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "surface": surface,
                "counts": counts,
                "served": served,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.coverage_counts import CoverageCounts  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        surface = d.pop("surface")

        counts = CoverageCounts.from_dict(d.pop("counts"))

        served = d.pop("served")

        translation_matrix_cell = cls(
            locale=locale,
            surface=surface,
            counts=counts,
            served=served,
        )

        translation_matrix_cell.additional_properties = d
        return translation_matrix_cell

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
