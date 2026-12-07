from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_listing_fees_data_item_banding import MarketplaceListingFeesDataItemBanding
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceListingFeesDataItem")


@_attrs_define
class MarketplaceListingFeesDataItem:
    """
    Attributes:
        package_id (UUID):
        priced (bool):
        price_minor (int | Unset):
        currency (str | Unset): ISO 4217 currency code (money is minor units + this code). Example: USD.
        fee_minor (int | Unset):
        you_receive_minor (int | Unset): price - fee, always.
        rate_bps (int | Unset): The band's rate, or the effective rate on a marginal schedule.
        banding (MarketplaceListingFeesDataItemBanding | Unset):
    """

    package_id: UUID
    priced: bool
    price_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    fee_minor: int | Unset = UNSET
    you_receive_minor: int | Unset = UNSET
    rate_bps: int | Unset = UNSET
    banding: MarketplaceListingFeesDataItemBanding | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        package_id = str(self.package_id)

        priced = self.priced

        price_minor = self.price_minor

        currency = self.currency

        fee_minor = self.fee_minor

        you_receive_minor = self.you_receive_minor

        rate_bps = self.rate_bps

        banding: str | Unset = UNSET
        if not isinstance(self.banding, Unset):
            banding = self.banding.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "package_id": package_id,
                "priced": priced,
            }
        )
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if fee_minor is not UNSET:
            field_dict["fee_minor"] = fee_minor
        if you_receive_minor is not UNSET:
            field_dict["you_receive_minor"] = you_receive_minor
        if rate_bps is not UNSET:
            field_dict["rate_bps"] = rate_bps
        if banding is not UNSET:
            field_dict["banding"] = banding

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        package_id = UUID(d.pop("package_id"))

        priced = d.pop("priced")

        price_minor = d.pop("price_minor", UNSET)

        currency = d.pop("currency", UNSET)

        fee_minor = d.pop("fee_minor", UNSET)

        you_receive_minor = d.pop("you_receive_minor", UNSET)

        rate_bps = d.pop("rate_bps", UNSET)

        _banding = d.pop("banding", UNSET)
        banding: MarketplaceListingFeesDataItemBanding | Unset
        if isinstance(_banding, Unset):
            banding = UNSET
        else:
            banding = MarketplaceListingFeesDataItemBanding(_banding)

        marketplace_listing_fees_data_item = cls(
            package_id=package_id,
            priced=priced,
            price_minor=price_minor,
            currency=currency,
            fee_minor=fee_minor,
            you_receive_minor=you_receive_minor,
            rate_bps=rate_bps,
            banding=banding,
        )

        marketplace_listing_fees_data_item.additional_properties = d
        return marketplace_listing_fees_data_item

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
