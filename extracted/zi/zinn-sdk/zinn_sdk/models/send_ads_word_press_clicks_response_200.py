from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SendAdsWordPressClicksResponse200")


@_attrs_define
class SendAdsWordPressClicksResponse200:
    """
    Attributes:
        received (int):
        clicks (int):
        stored (int):
        suspected (int):
    """

    received: int
    clicks: int
    stored: int
    suspected: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        received = self.received

        clicks = self.clicks

        stored = self.stored

        suspected = self.suspected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "received": received,
                "clicks": clicks,
                "stored": stored,
                "suspected": suspected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        received = d.pop("received")

        clicks = d.pop("clicks")

        stored = d.pop("stored")

        suspected = d.pop("suspected")

        send_ads_word_press_clicks_response_200 = cls(
            received=received,
            clicks=clicks,
            stored=stored,
            suspected=suspected,
        )

        send_ads_word_press_clicks_response_200.additional_properties = d
        return send_ads_word_press_clicks_response_200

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
