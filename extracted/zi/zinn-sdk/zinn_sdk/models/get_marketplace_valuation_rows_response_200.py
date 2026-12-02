from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_valuation_rows import MarketplaceValuationRows


T = TypeVar("T", bound="GetMarketplaceValuationRowsResponse200")


@_attrs_define
class GetMarketplaceValuationRowsResponse200:
    """
    Attributes:
        data (MarketplaceValuationRows): s1014 L69 (docs/1068 Q9) — every dated multiple band and adjustment row, newest
            first per key; `in_force` marks the row that applies today. Rows are never edited or deleted.
    """

    data: MarketplaceValuationRows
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
        from ..models.marketplace_valuation_rows import MarketplaceValuationRows  # noqa: PLC0415

        d = dict(src_dict)
        data = MarketplaceValuationRows.from_dict(d.pop("data"))

        get_marketplace_valuation_rows_response_200 = cls(
            data=data,
        )

        get_marketplace_valuation_rows_response_200.additional_properties = d
        return get_marketplace_valuation_rows_response_200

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
