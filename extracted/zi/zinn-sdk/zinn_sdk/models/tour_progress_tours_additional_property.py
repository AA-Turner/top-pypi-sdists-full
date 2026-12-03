from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tour_progress_tours_additional_property_status import TourProgressToursAdditionalPropertyStatus

T = TypeVar("T", bound="TourProgressToursAdditionalProperty")


@_attrs_define
class TourProgressToursAdditionalProperty:
    """
    Attributes:
        step (int): The zero-based step the person is on (or left the tour at).
        status (TourProgressToursAdditionalPropertyStatus):
        at (str): When this entry was last written (ISO 8601).
    """

    step: int
    status: TourProgressToursAdditionalPropertyStatus
    at: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step = self.step

        status = self.status.value

        at = self.at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "status": status,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        step = d.pop("step")

        status = TourProgressToursAdditionalPropertyStatus(d.pop("status"))

        at = d.pop("at")

        tour_progress_tours_additional_property = cls(
            step=step,
            status=status,
            at=at,
        )

        tour_progress_tours_additional_property.additional_properties = d
        return tour_progress_tours_additional_property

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
