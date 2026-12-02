from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SendAdsWordPressRefundsResponse200")


@_attrs_define
class SendAdsWordPressRefundsResponse200:
    """
    Attributes:
        retracted (int):
        restated (int):
        already (int):
        not_found (int):
    """

    retracted: int
    restated: int
    already: int
    not_found: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        retracted = self.retracted

        restated = self.restated

        already = self.already

        not_found = self.not_found

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "retracted": retracted,
                "restated": restated,
                "already": already,
                "not_found": not_found,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        retracted = d.pop("retracted")

        restated = d.pop("restated")

        already = d.pop("already")

        not_found = d.pop("not_found")

        send_ads_word_press_refunds_response_200 = cls(
            retracted=retracted,
            restated=restated,
            already=already,
            not_found=not_found,
        )

        send_ads_word_press_refunds_response_200.additional_properties = d
        return send_ads_word_press_refunds_response_200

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
