from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brand_bidder_source import AdsBrandBidderSource

T = TypeVar("T", bound="AdsBrandBidder")


@_attrs_define
class AdsBrandBidder:
    """
    Attributes:
        id (UUID):
        key (str): The competitor's domain (from Auction Insights), or `unnamed`.
        source (AdsBrandBidderSource):
        share_bp (int): Their impression share (Auction Insights) or our share lost to ad rank — basis points.
        top_share_bp (int): Our absolute-top share on the brand keywords — basis points.
        first_seen_at (datetime.datetime):
        last_seen_at (datetime.datetime):
        new (bool): Not yet marked seen on the dashboard.
        mailed (bool): Already said in the daily e-mail (never said twice).
    """

    id: UUID
    key: str
    source: AdsBrandBidderSource
    share_bp: int
    top_share_bp: int
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    new: bool
    mailed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        source = self.source.value

        share_bp = self.share_bp

        top_share_bp = self.top_share_bp

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        new = self.new

        mailed = self.mailed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "source": source,
                "share_bp": share_bp,
                "top_share_bp": top_share_bp,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
                "new": new,
                "mailed": mailed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        source = AdsBrandBidderSource(d.pop("source"))

        share_bp = d.pop("share_bp")

        top_share_bp = d.pop("top_share_bp")

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        new = d.pop("new")

        mailed = d.pop("mailed")

        ads_brand_bidder = cls(
            id=id,
            key=key,
            source=source,
            share_bp=share_bp,
            top_share_bp=top_share_bp,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            new=new,
            mailed=mailed,
        )

        ads_brand_bidder.additional_properties = d
        return ads_brand_bidder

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
