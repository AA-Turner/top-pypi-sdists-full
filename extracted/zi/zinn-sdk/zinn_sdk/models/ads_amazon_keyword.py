from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAmazonKeyword")


@_attrs_define
class AdsAmazonKeyword:
    """One Amazon Ads keyword and its bid (AMZBIDS); `bid_micros` null = the ad group's default bid.

    Attributes:
        id (str):
        text (str):
        match_type (str):
        state (str):
        bid_micros (int | None):
    """

    id: str
    text: str
    match_type: str
    state: str
    bid_micros: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        text = self.text

        match_type = self.match_type

        state = self.state

        bid_micros: int | None
        bid_micros = self.bid_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "text": text,
                "match_type": match_type,
                "state": state,
                "bid_micros": bid_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        text = d.pop("text")

        match_type = d.pop("match_type")

        state = d.pop("state")

        def _parse_bid_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bid_micros = _parse_bid_micros(d.pop("bid_micros"))

        ads_amazon_keyword = cls(
            id=id,
            text=text,
            match_type=match_type,
            state=state,
            bid_micros=bid_micros,
        )

        ads_amazon_keyword.additional_properties = d
        return ads_amazon_keyword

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
