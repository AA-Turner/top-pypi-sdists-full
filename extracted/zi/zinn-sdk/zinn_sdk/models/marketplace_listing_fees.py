from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_listing_fees_banding import MarketplaceListingFeesBanding

if TYPE_CHECKING:
    from ..models.marketplace_listing_fees_bands_item import MarketplaceListingFeesBandsItem
    from ..models.marketplace_listing_fees_data_item import MarketplaceListingFeesDataItem


T = TypeVar("T", bound="MarketplaceListingFees")


@_attrs_define
class MarketplaceListingFees:
    """
    Attributes:
        data (list[MarketplaceListingFeesDataItem]):
        banding (MarketplaceListingFeesBanding): Blank when the flat commission rate prices this listing.
        bands (list[MarketplaceListingFeesBandsItem]): The tier schedule, lowest band first; empty when not tiered.
    """

    data: list[MarketplaceListingFeesDataItem]
    banding: MarketplaceListingFeesBanding
    bands: list[MarketplaceListingFeesBandsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        banding = self.banding.value

        bands = []
        for bands_item_data in self.bands:
            bands_item = bands_item_data.to_dict()
            bands.append(bands_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "banding": banding,
                "bands": bands,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_listing_fees_bands_item import MarketplaceListingFeesBandsItem  # noqa: PLC0415
        from ..models.marketplace_listing_fees_data_item import MarketplaceListingFeesDataItem  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplaceListingFeesDataItem.from_dict(data_item_data)

            data.append(data_item)

        banding = MarketplaceListingFeesBanding(d.pop("banding"))

        bands = []
        _bands = d.pop("bands")
        for bands_item_data in _bands:
            bands_item = MarketplaceListingFeesBandsItem.from_dict(bands_item_data)

            bands.append(bands_item)

        marketplace_listing_fees = cls(
            data=data,
            banding=banding,
            bands=bands,
        )

        marketplace_listing_fees.additional_properties = d
        return marketplace_listing_fees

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
