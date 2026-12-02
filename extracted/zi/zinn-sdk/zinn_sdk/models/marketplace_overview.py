from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_hub_card import MarketplaceHubCard
    from ..models.marketplace_hub_vertical import MarketplaceHubVertical
    from ..models.marketplace_recent_sale import MarketplaceRecentSale


T = TypeVar("T", bound="MarketplaceOverview")


@_attrs_define
class MarketplaceOverview:
    """
    Attributes:
        verticals (list[MarketplaceHubVertical]):
        latest (list[MarketplaceHubCard]):
        recently_sold (list[MarketplaceRecentSale]):
        total_listings (int):
    """

    verticals: list[MarketplaceHubVertical]
    latest: list[MarketplaceHubCard]
    recently_sold: list[MarketplaceRecentSale]
    total_listings: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verticals = []
        for verticals_item_data in self.verticals:
            verticals_item = verticals_item_data.to_dict()
            verticals.append(verticals_item)

        latest = []
        for latest_item_data in self.latest:
            latest_item = latest_item_data.to_dict()
            latest.append(latest_item)

        recently_sold = []
        for recently_sold_item_data in self.recently_sold:
            recently_sold_item = recently_sold_item_data.to_dict()
            recently_sold.append(recently_sold_item)

        total_listings = self.total_listings

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verticals": verticals,
                "latest": latest,
                "recently_sold": recently_sold,
                "total_listings": total_listings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_hub_card import MarketplaceHubCard  # noqa: PLC0415
        from ..models.marketplace_hub_vertical import MarketplaceHubVertical  # noqa: PLC0415
        from ..models.marketplace_recent_sale import MarketplaceRecentSale  # noqa: PLC0415

        d = dict(src_dict)
        verticals = []
        _verticals = d.pop("verticals")
        for verticals_item_data in _verticals:
            verticals_item = MarketplaceHubVertical.from_dict(verticals_item_data)

            verticals.append(verticals_item)

        latest = []
        _latest = d.pop("latest")
        for latest_item_data in _latest:
            latest_item = MarketplaceHubCard.from_dict(latest_item_data)

            latest.append(latest_item)

        recently_sold = []
        _recently_sold = d.pop("recently_sold")
        for recently_sold_item_data in _recently_sold:
            recently_sold_item = MarketplaceRecentSale.from_dict(recently_sold_item_data)

            recently_sold.append(recently_sold_item)

        total_listings = d.pop("total_listings")

        marketplace_overview = cls(
            verticals=verticals,
            latest=latest,
            recently_sold=recently_sold,
            total_listings=total_listings,
        )

        marketplace_overview.additional_properties = d
        return marketplace_overview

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
