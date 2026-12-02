from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_line_discount_scope import ResellerLineDiscountScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerLineDiscount")


@_attrs_define
class ResellerLineDiscount:
    """
    Attributes:
        product_line (str): The product-line code, e.g. `zinn_campaigns`.
        discount_bps (int): The discount off list on this line, in basis points.
        scope (ResellerLineDiscountScope): Which platform-wide rate applies; empty when none is in force.
        included_in_fair_use (bool | Unset): True for a line whose plans host a site: on a flat reseller tier (Starter,
            Launch, Pro, Scale) a client's hosting on it is inside the tier's fair use and carries NO per-client wholesale
            charge, so `discount_bps` applies only to a reseller still on a legacy plan or a trial. False for every other
            line, where `discount_bps` is the charge.
    """

    product_line: str
    discount_bps: int
    scope: ResellerLineDiscountScope
    included_in_fair_use: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        discount_bps = self.discount_bps

        scope = self.scope.value

        included_in_fair_use = self.included_in_fair_use

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "discount_bps": discount_bps,
                "scope": scope,
            }
        )
        if included_in_fair_use is not UNSET:
            field_dict["included_in_fair_use"] = included_in_fair_use

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_line = d.pop("product_line")

        discount_bps = d.pop("discount_bps")

        scope = ResellerLineDiscountScope(d.pop("scope"))

        included_in_fair_use = d.pop("included_in_fair_use", UNSET)

        reseller_line_discount = cls(
            product_line=product_line,
            discount_bps=discount_bps,
            scope=scope,
            included_in_fair_use=included_in_fair_use,
        )

        reseller_line_discount.additional_properties = d
        return reseller_line_discount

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
