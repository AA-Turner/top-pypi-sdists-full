from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.paid_resource_state import PaidResourceState

T = TypeVar("T", bound="PaidResourceListTotalsItem")


@_attrs_define
class PaidResourceListTotalsItem:
    """
    Attributes:
        currency (str):
        state (PaidResourceState): in_use — a platform record, product or person claims it. idle — bought for a product
            that has not been wired to it (the one to wire, not cancel). unattributed — nothing claims it. locked — the
            supplier locked it (Hetzner's unpaid-account signal). renewal_overdue — a monthly-in-arrears renewal fell a full
            cycle behind. cancelled — cancelled, billing to term.
        monthly_cost_minor (int):
    """

    currency: str
    state: PaidResourceState
    monthly_cost_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        state = self.state.value

        monthly_cost_minor = self.monthly_cost_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "state": state,
                "monthly_cost_minor": monthly_cost_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        state = PaidResourceState(d.pop("state"))

        monthly_cost_minor = d.pop("monthly_cost_minor")

        paid_resource_list_totals_item = cls(
            currency=currency,
            state=state,
            monthly_cost_minor=monthly_cost_minor,
        )

        paid_resource_list_totals_item.additional_properties = d
        return paid_resource_list_totals_item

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
