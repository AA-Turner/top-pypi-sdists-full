from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.send_ads_word_press_clicks_body_hits_item import SendAdsWordPressClicksBodyHitsItem


T = TypeVar("T", bound="SendAdsWordPressClicksBody")


@_attrs_define
class SendAdsWordPressClicksBody:
    """
    Attributes:
        hits (list[SendAdsWordPressClicksBodyHitsItem]):
    """

    hits: list[SendAdsWordPressClicksBodyHitsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hits = []
        for hits_item_data in self.hits:
            hits_item = hits_item_data.to_dict()
            hits.append(hits_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hits": hits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.send_ads_word_press_clicks_body_hits_item import SendAdsWordPressClicksBodyHitsItem  # noqa: PLC0415

        d = dict(src_dict)
        hits = []
        _hits = d.pop("hits")
        for hits_item_data in _hits:
            hits_item = SendAdsWordPressClicksBodyHitsItem.from_dict(hits_item_data)

            hits.append(hits_item)

        send_ads_word_press_clicks_body = cls(
            hits=hits,
        )

        send_ads_word_press_clicks_body.additional_properties = d
        return send_ads_word_press_clicks_body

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
