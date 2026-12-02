from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_listing_deal_room_policy import MarketplaceListingDealRoomPolicy
    from ..models.marketplace_listing_deal_room_signatures_item import MarketplaceListingDealRoomSignaturesItem


T = TypeVar("T", bound="MarketplaceListingDealRoom")


@_attrs_define
class MarketplaceListingDealRoom:
    """s1014 L69 (docs/1068 §6) — the seller's deal-room choice for one listing.

    Attributes:
        available (bool):
        policy (MarketplaceListingDealRoomPolicy):
        signatures (list[MarketplaceListingDealRoomSignaturesItem]):
    """

    available: bool
    policy: MarketplaceListingDealRoomPolicy
    signatures: list[MarketplaceListingDealRoomSignaturesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        policy = self.policy.to_dict()

        signatures = []
        for signatures_item_data in self.signatures:
            signatures_item = signatures_item_data.to_dict()
            signatures.append(signatures_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "policy": policy,
                "signatures": signatures,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_listing_deal_room_policy import MarketplaceListingDealRoomPolicy  # noqa: PLC0415
        from ..models.marketplace_listing_deal_room_signatures_item import MarketplaceListingDealRoomSignaturesItem  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        policy = MarketplaceListingDealRoomPolicy.from_dict(d.pop("policy"))

        signatures = []
        _signatures = d.pop("signatures")
        for signatures_item_data in _signatures:
            signatures_item = MarketplaceListingDealRoomSignaturesItem.from_dict(signatures_item_data)

            signatures.append(signatures_item)

        marketplace_listing_deal_room = cls(
            available=available,
            policy=policy,
            signatures=signatures,
        )

        marketplace_listing_deal_room.additional_properties = d
        return marketplace_listing_deal_room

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
