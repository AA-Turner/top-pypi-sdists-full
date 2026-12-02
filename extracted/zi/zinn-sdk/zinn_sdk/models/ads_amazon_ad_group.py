from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_amazon_keyword import AdsAmazonKeyword


T = TypeVar("T", bound="AdsAmazonAdGroup")


@_attrs_define
class AdsAmazonAdGroup:
    """One Amazon Ads ad group, its default bid and its keywords (AMZBIDS).

    Attributes:
        id (str):
        name (str):
        state (str):
        default_bid_micros (int):
        keywords (list[AdsAmazonKeyword]):
    """

    id: str
    name: str
    state: str
    default_bid_micros: int
    keywords: list[AdsAmazonKeyword]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        state = self.state

        default_bid_micros = self.default_bid_micros

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "state": state,
                "default_bid_micros": default_bid_micros,
                "keywords": keywords,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_amazon_keyword import AdsAmazonKeyword  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        state = d.pop("state")

        default_bid_micros = d.pop("default_bid_micros")

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = AdsAmazonKeyword.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        ads_amazon_ad_group = cls(
            id=id,
            name=name,
            state=state,
            default_bid_micros=default_bid_micros,
            keywords=keywords,
        )

        ads_amazon_ad_group.additional_properties = d
        return ads_amazon_ad_group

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
