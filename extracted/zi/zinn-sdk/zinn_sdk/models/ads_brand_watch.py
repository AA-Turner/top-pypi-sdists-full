from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_brand_bidder import AdsBrandBidder
    from ..models.ads_brand_watch_settings import AdsBrandWatchSettings


T = TypeVar("T", bound="AdsBrandWatch")


@_attrs_define
class AdsBrandWatch:
    """za-N9 (docs/1006 §80) — a connection's competitor watch: its settings, and the competitors seen bidding on its brand
    terms.

        Attributes:
            settings (AdsBrandWatchSettings):
            bidders (list[AdsBrandBidder]):
            new (int): Alerts not yet marked seen.
    """

    settings: AdsBrandWatchSettings
    bidders: list[AdsBrandBidder]
    new: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        settings = self.settings.to_dict()

        bidders = []
        for bidders_item_data in self.bidders:
            bidders_item = bidders_item_data.to_dict()
            bidders.append(bidders_item)

        new = self.new

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "settings": settings,
                "bidders": bidders,
                "new": new,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brand_bidder import AdsBrandBidder  # noqa: PLC0415
        from ..models.ads_brand_watch_settings import AdsBrandWatchSettings  # noqa: PLC0415

        d = dict(src_dict)
        settings = AdsBrandWatchSettings.from_dict(d.pop("settings"))

        bidders = []
        _bidders = d.pop("bidders")
        for bidders_item_data in _bidders:
            bidders_item = AdsBrandBidder.from_dict(bidders_item_data)

            bidders.append(bidders_item)

        new = d.pop("new")

        ads_brand_watch = cls(
            settings=settings,
            bidders=bidders,
            new=new,
        )

        ads_brand_watch.additional_properties = d
        return ads_brand_watch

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
