from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_choice import MarketplaceChoice
    from ..models.marketplace_listing_type import MarketplaceListingType


T = TypeVar("T", bound="MarketplaceListingTypeList")


@_attrs_define
class MarketplaceListingTypeList:
    """
    Attributes:
        data (list[MarketplaceListingType]):
        total (int):
        tax_service_types (list[MarketplaceChoice]):
    """

    data: list[MarketplaceListingType]
    total: int
    tax_service_types: list[MarketplaceChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        tax_service_types = []
        for tax_service_types_item_data in self.tax_service_types:
            tax_service_types_item = tax_service_types_item_data.to_dict()
            tax_service_types.append(tax_service_types_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "tax_service_types": tax_service_types,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_choice import MarketplaceChoice  # noqa: PLC0415
        from ..models.marketplace_listing_type import MarketplaceListingType  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplaceListingType.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        tax_service_types = []
        _tax_service_types = d.pop("tax_service_types")
        for tax_service_types_item_data in _tax_service_types:
            tax_service_types_item = MarketplaceChoice.from_dict(tax_service_types_item_data)

            tax_service_types.append(tax_service_types_item)

        marketplace_listing_type_list = cls(
            data=data,
            total=total,
            tax_service_types=tax_service_types,
        )

        marketplace_listing_type_list.additional_properties = d
        return marketplace_listing_type_list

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
