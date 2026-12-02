from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListAdsBidLadderResponse200Sufficiency")


@_attrs_define
class ListAdsBidLadderResponse200Sufficiency:
    """LADDERFIX: the data-sufficiency gate — the campaign's own primary conversions in 30 days a move onto each conversion
    strategy needs (config, 15 by default).

        Attributes:
            conversions (int):
            target_cpa (int):
            value (int): Conversions WITH a value, for Maximise conversion value and target ROAS.
    """

    conversions: int
    target_cpa: int
    value: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        conversions = self.conversions

        target_cpa = self.target_cpa

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "conversions": conversions,
                "target_cpa": target_cpa,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        conversions = d.pop("conversions")

        target_cpa = d.pop("target_cpa")

        value = d.pop("value")

        list_ads_bid_ladder_response_200_sufficiency = cls(
            conversions=conversions,
            target_cpa=target_cpa,
            value=value,
        )

        list_ads_bid_ladder_response_200_sufficiency.additional_properties = d
        return list_ads_bid_ladder_response_200_sufficiency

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
