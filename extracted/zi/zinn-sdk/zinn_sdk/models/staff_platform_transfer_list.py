from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.staff_platform_transfer import StaffPlatformTransfer
    from ..models.staff_platform_transfer_list_vendors_item import StaffPlatformTransferListVendorsItem


T = TypeVar("T", bound="StaffPlatformTransferList")


@_attrs_define
class StaffPlatformTransferList:
    """
    Attributes:
        data (list[StaffPlatformTransfer]):
        total (int): The true number of matching transfers, beside a capped page.
        returned (int):
        vendors (list[StaffPlatformTransferListVendorsItem] | Unset): The vendor registry the engine elects from, so the
            screen's dropdown is not a second list typed into the SPA. `estimated_cost_amount_minor` is a published list
            price less our partner discount — an estimate, superseded per job by the recorded invoice.
    """

    data: list[StaffPlatformTransfer]
    total: int
    returned: int
    vendors: list[StaffPlatformTransferListVendorsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        returned = self.returned

        vendors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.vendors, Unset):
            vendors = []
            for vendors_item_data in self.vendors:
                vendors_item = vendors_item_data.to_dict()
                vendors.append(vendors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "returned": returned,
            }
        )
        if vendors is not UNSET:
            field_dict["vendors"] = vendors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.staff_platform_transfer import StaffPlatformTransfer  # noqa: PLC0415
        from ..models.staff_platform_transfer_list_vendors_item import StaffPlatformTransferListVendorsItem  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = StaffPlatformTransfer.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        returned = d.pop("returned")

        _vendors = d.pop("vendors", UNSET)
        vendors: list[StaffPlatformTransferListVendorsItem] | Unset = UNSET
        if _vendors is not UNSET:
            vendors = []
            for vendors_item_data in _vendors:
                vendors_item = StaffPlatformTransferListVendorsItem.from_dict(vendors_item_data)

                vendors.append(vendors_item)

        staff_platform_transfer_list = cls(
            data=data,
            total=total,
            returned=returned,
            vendors=vendors,
        )

        staff_platform_transfer_list.additional_properties = d
        return staff_platform_transfer_list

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
