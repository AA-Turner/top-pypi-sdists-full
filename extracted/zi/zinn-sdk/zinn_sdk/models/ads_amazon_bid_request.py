from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdsAmazonBidRequest")


@_attrs_define
class AdsAmazonBidRequest:
    """
    Attributes:
        bid_micros (int): The new bid in micros of the profile currency (1 unit = 1,000,000).
    """

    bid_micros: int

    def to_dict(self) -> dict[str, Any]:
        bid_micros = self.bid_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "bid_micros": bid_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        bid_micros = d.pop("bid_micros")

        ads_amazon_bid_request = cls(
            bid_micros=bid_micros,
        )

        return ads_amazon_bid_request
