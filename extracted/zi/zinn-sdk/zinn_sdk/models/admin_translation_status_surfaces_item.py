from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.coverage_counts import CoverageCounts
    from ..models.translation_axis import TranslationAxis


T = TypeVar("T", bound="AdminTranslationStatusSurfacesItem")


@_attrs_define
class AdminTranslationStatusSurfacesItem:
    """
    Attributes:
        axis (TranslationAxis):
        counts (CoverageCounts): A tally of locales by translation status for one (surface, locale) group. Every status
            of `TranslationStatus` appears, always — the engine derives this from `StatusCounts.as_payload()` rather than
            enumerating keys per call site.
    """

    axis: TranslationAxis
    counts: CoverageCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        axis = self.axis.to_dict()

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "axis": axis,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.coverage_counts import CoverageCounts  # noqa: PLC0415
        from ..models.translation_axis import TranslationAxis  # noqa: PLC0415

        d = dict(src_dict)
        axis = TranslationAxis.from_dict(d.pop("axis"))

        counts = CoverageCounts.from_dict(d.pop("counts"))

        admin_translation_status_surfaces_item = cls(
            axis=axis,
            counts=counts,
        )

        admin_translation_status_surfaces_item.additional_properties = d
        return admin_translation_status_surfaces_item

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
