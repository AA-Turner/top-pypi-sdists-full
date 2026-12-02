from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_totals_by_currency_item import AffiliateTotalsByCurrencyItem


T = TypeVar("T", bound="AffiliateTotals")


@_attrs_define
class AffiliateTotals:
    """
    Attributes:
        by_currency (list[AffiliateTotalsByCurrencyItem]): Earnings per currency. Deliberately not summed across
            currencies — one total over mixed currencies is wrong in every one of them.
    """

    by_currency: list[AffiliateTotalsByCurrencyItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "by_currency": by_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_totals_by_currency_item import AffiliateTotalsByCurrencyItem  # noqa: PLC0415

        d = dict(src_dict)
        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = AffiliateTotalsByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        affiliate_totals = cls(
            by_currency=by_currency,
        )

        affiliate_totals.additional_properties = d
        return affiliate_totals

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
