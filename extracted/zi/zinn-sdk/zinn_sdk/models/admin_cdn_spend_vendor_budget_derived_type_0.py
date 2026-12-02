from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminCdnSpendVendorBudgetDerivedType0")


@_attrs_define
class AdminCdnSpendVendorBudgetDerivedType0:
    """DAY-0881: the numbers in a basis the monthly re-derivation wrote (`max($5, ceil5(1.5 x last month's V2 spend))`), so
    the console can say it as a sentence; null for a staff-typed or seeded basis.

        Attributes:
            period (str): YYYY-MM the budget is for
            from_period (str): YYYY-MM whose measured spend it was derived from
            spend_micros (int):
            budget_micros (int):
    """

    period: str
    from_period: str
    spend_micros: int
    budget_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period = self.period

        from_period = self.from_period

        spend_micros = self.spend_micros

        budget_micros = self.budget_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period": period,
                "from_period": from_period,
                "spend_micros": spend_micros,
                "budget_micros": budget_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period = d.pop("period")

        from_period = d.pop("from_period")

        spend_micros = d.pop("spend_micros")

        budget_micros = d.pop("budget_micros")

        admin_cdn_spend_vendor_budget_derived_type_0 = cls(
            period=period,
            from_period=from_period,
            spend_micros=spend_micros,
            budget_micros=budget_micros,
        )

        admin_cdn_spend_vendor_budget_derived_type_0.additional_properties = d
        return admin_cdn_spend_vendor_budget_derived_type_0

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
