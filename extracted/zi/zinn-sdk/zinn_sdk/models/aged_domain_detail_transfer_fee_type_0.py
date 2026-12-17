from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgedDomainDetailTransferFeeType0")


@_attrs_define
class AgedDomainDetailTransferFeeType0:
    """AGEDORDER r6 (null for a managed `.id` name): the transfer-in fee line "move it into my Zinn® account" adds at
    checkout (our standard transfer-in price for the TLD, cart currency). Null: the TLD has no transfer price, so the
    domain can only be delivered by transfer code.

        Attributes:
            minor (int):
            currency (str):
    """

    minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        minor = self.minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "minor": minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        minor = d.pop("minor")

        currency = d.pop("currency")

        aged_domain_detail_transfer_fee_type_0 = cls(
            minor=minor,
            currency=currency,
        )

        aged_domain_detail_transfer_fee_type_0.additional_properties = d
        return aged_domain_detail_transfer_fee_type_0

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
