from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_buyer_funds_check import MarketplaceBuyerFundsCheck


T = TypeVar("T", bound="RecordMarketplaceBuyerFundsCheckResponse201")


@_attrs_define
class RecordMarketplaceBuyerFundsCheckResponse201:
    """
    Attributes:
        data (MarketplaceBuyerFundsCheck): s1014 L69 (docs/1068 §7, Q11) — staff saw proof that a buyer org can pay up
            to `amount_minor` (integer minor units) in `currency`, until `expires_at`.
    """

    data: MarketplaceBuyerFundsCheck
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_buyer_funds_check import MarketplaceBuyerFundsCheck  # noqa: PLC0415

        d = dict(src_dict)
        data = MarketplaceBuyerFundsCheck.from_dict(d.pop("data"))

        record_marketplace_buyer_funds_check_response_201 = cls(
            data=data,
        )

        record_marketplace_buyer_funds_check_response_201.additional_properties = d
        return record_marketplace_buyer_funds_check_response_201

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
