from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tour_progress_tours import TourProgressTours


T = TypeVar("T", bound="TourProgress")


@_attrs_define
class TourProgress:
    """P1-074. Product-tour progress, keyed by tour id.

    Attributes:
        tours (TourProgressTours):
    """

    tours: TourProgressTours
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tours = self.tours.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tours": tours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tour_progress_tours import TourProgressTours  # noqa: PLC0415

        d = dict(src_dict)
        tours = TourProgressTours.from_dict(d.pop("tours"))

        tour_progress = cls(
            tours=tours,
        )

        tour_progress.additional_properties = d
        return tour_progress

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
