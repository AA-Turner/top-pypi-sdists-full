from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.ads_measurement_health_uploads_data_item import AdsMeasurementHealthUploadsDataItem


T = TypeVar("T", bound="AdsMeasurementHealthUploads")


@_attrs_define
class AdsMeasurementHealthUploads:
    """
    Attributes:
        failing (int):
        data (list[AdsMeasurementHealthUploadsDataItem]):
    """

    failing: int
    data: list[AdsMeasurementHealthUploadsDataItem]

    def to_dict(self) -> dict[str, Any]:
        failing = self.failing

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "failing": failing,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_measurement_health_uploads_data_item import AdsMeasurementHealthUploadsDataItem  # noqa: PLC0415

        d = dict(src_dict)
        failing = d.pop("failing")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsMeasurementHealthUploadsDataItem.from_dict(data_item_data)

            data.append(data_item)

        ads_measurement_health_uploads = cls(
            failing=failing,
            data=data,
        )

        return ads_measurement_health_uploads
