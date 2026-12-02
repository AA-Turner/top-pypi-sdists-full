from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_valuation_estimate_inputs_item_basis import MarketplaceValuationEstimateInputsItemBasis
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceValuationEstimateInputsItem")


@_attrs_define
class MarketplaceValuationEstimateInputsItem:
    """
    Attributes:
        key (str):
        basis (MarketplaceValuationEstimateInputsItemBasis):
        by (str | Unset):
        at (str | Unset):
        value_minor (int | Unset):
        currency (str | Unset):
        value (Any | Unset):
    """

    key: str
    basis: MarketplaceValuationEstimateInputsItemBasis
    by: str | Unset = UNSET
    at: str | Unset = UNSET
    value_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    value: Any | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        basis = self.basis.value

        by = self.by

        at = self.at

        value_minor = self.value_minor

        currency = self.currency

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "basis": basis,
            }
        )
        if by is not UNSET:
            field_dict["by"] = by
        if at is not UNSET:
            field_dict["at"] = at
        if value_minor is not UNSET:
            field_dict["value_minor"] = value_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        basis = MarketplaceValuationEstimateInputsItemBasis(d.pop("basis"))

        by = d.pop("by", UNSET)

        at = d.pop("at", UNSET)

        value_minor = d.pop("value_minor", UNSET)

        currency = d.pop("currency", UNSET)

        value = d.pop("value", UNSET)

        marketplace_valuation_estimate_inputs_item = cls(
            key=key,
            basis=basis,
            by=by,
            at=at,
            value_minor=value_minor,
            currency=currency,
            value=value,
        )

        marketplace_valuation_estimate_inputs_item.additional_properties = d
        return marketplace_valuation_estimate_inputs_item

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
