from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.receive_ads_stock_webhook_response_200_data_note import ReceiveAdsStockWebhookResponse200DataNote

T = TypeVar("T", bound="ReceiveAdsStockWebhookResponse200Data")


@_attrs_define
class ReceiveAdsStockWebhookResponse200Data:
    """
    Attributes:
        note (ReceiveAdsStockWebhookResponse200DataNote):
    """

    note: ReceiveAdsStockWebhookResponse200DataNote
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        note = self.note.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "note": note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        note = ReceiveAdsStockWebhookResponse200DataNote(d.pop("note"))

        receive_ads_stock_webhook_response_200_data = cls(
            note=note,
        )

        receive_ads_stock_webhook_response_200_data.additional_properties = d
        return receive_ads_stock_webhook_response_200_data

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
