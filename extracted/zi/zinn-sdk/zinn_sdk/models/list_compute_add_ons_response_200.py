from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_add_on_offer import ComputeAddOnOffer


T = TypeVar("T", bound="ListComputeAddOnsResponse200")


@_attrs_define
class ListComputeAddOnsResponse200:
    """
    Attributes:
        data (list[ComputeAddOnOffer]):
    """

    data: list[ComputeAddOnOffer]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_add_on_offer import ComputeAddOnOffer  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeAddOnOffer.from_dict(data_item_data)

            data.append(data_item)

        list_compute_add_ons_response_200 = cls(
            data=data,
        )

        return list_compute_add_ons_response_200
