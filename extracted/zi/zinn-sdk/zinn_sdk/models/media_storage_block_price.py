from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.media_storage_block_price_interval import MediaStorageBlockPriceInterval

T = TypeVar("T", bound="MediaStorageBlockPrice")


@_attrs_define
class MediaStorageBlockPrice:
    """
    Attributes:
        amount_minor (int): Integer minor units of `currency` — never a float, never formatted.
        currency (str): ISO 4217, uppercase.
        per_gb (int): Gigabytes in one priced block. Overage is charged per whole block, rounded up.
        interval (MediaStorageBlockPriceInterval): The period the price is charged over. Stated rather than implied: a
            recurring price with no period on it reads as one-off, and on a meter that is an order-of-magnitude
            misunderstanding in the customer's disfavour.
    """

    amount_minor: int
    currency: str
    per_gb: int
    interval: MediaStorageBlockPriceInterval
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        per_gb = self.per_gb

        interval = self.interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
                "per_gb": per_gb,
                "interval": interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        per_gb = d.pop("per_gb")

        interval = MediaStorageBlockPriceInterval(d.pop("interval"))

        media_storage_block_price = cls(
            amount_minor=amount_minor,
            currency=currency,
            per_gb=per_gb,
            interval=interval,
        )

        media_storage_block_price.additional_properties = d
        return media_storage_block_price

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
