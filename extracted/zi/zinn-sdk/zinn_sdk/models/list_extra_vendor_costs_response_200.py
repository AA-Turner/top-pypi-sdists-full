from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.extra_vendor_cost import ExtraVendorCost


T = TypeVar("T", bound="ListExtraVendorCostsResponse200")


@_attrs_define
class ListExtraVendorCostsResponse200:
    """
    Attributes:
        data (list[ExtraVendorCost]):
        total (int):
        pass_through_count (int): How many rows carry a recorded cost above zero.
        unrecorded_count (int): How many nobody has priced yet. Shown rather than hidden: it is the honest state of the
            catalogue, and an unrecorded row must not read as a decision that the add-on is free.
    """

    data: list[ExtraVendorCost]
    total: int
    pass_through_count: int
    unrecorded_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        pass_through_count = self.pass_through_count

        unrecorded_count = self.unrecorded_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "pass_through_count": pass_through_count,
                "unrecorded_count": unrecorded_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra_vendor_cost import ExtraVendorCost  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ExtraVendorCost.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        pass_through_count = d.pop("pass_through_count")

        unrecorded_count = d.pop("unrecorded_count")

        list_extra_vendor_costs_response_200 = cls(
            data=data,
            total=total,
            pass_through_count=pass_through_count,
            unrecorded_count=unrecorded_count,
        )

        list_extra_vendor_costs_response_200.additional_properties = d
        return list_extra_vendor_costs_response_200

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
