from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_credit_state import CdnCreditState
from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnCredit")


@_attrs_define
class CdnCredit:
    """
    Attributes:
        currency (str):
        balance_minor (int):
        spend_cap_minor (int): The customer's own ceiling. Enforced, not advisory.
        spent_period_minor (int):
        min_spend_cap_minor (int): The lowest cap the platform accepts.
        auto_top_up (bool): On by default. Refills the balance so serving continues **below** the cap; it never raises
            the cap.
        auto_top_up_amount_minor (int):
        state (CdnCreditState):
        paused_reason (str | Unset):
        worst_case_overshoot_minor (int | Unset): How far past the cap spending can run before the next usage sample
            stops it. Reported rather than hidden: the cap cannot be exact, and a product promising a ceiling it cannot hold
            is worse than one that states the tolerance.
    """

    currency: str
    balance_minor: int
    spend_cap_minor: int
    spent_period_minor: int
    min_spend_cap_minor: int
    auto_top_up: bool
    auto_top_up_amount_minor: int
    state: CdnCreditState
    paused_reason: str | Unset = UNSET
    worst_case_overshoot_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        balance_minor = self.balance_minor

        spend_cap_minor = self.spend_cap_minor

        spent_period_minor = self.spent_period_minor

        min_spend_cap_minor = self.min_spend_cap_minor

        auto_top_up = self.auto_top_up

        auto_top_up_amount_minor = self.auto_top_up_amount_minor

        state = self.state.value

        paused_reason = self.paused_reason

        worst_case_overshoot_minor = self.worst_case_overshoot_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "balance_minor": balance_minor,
                "spend_cap_minor": spend_cap_minor,
                "spent_period_minor": spent_period_minor,
                "min_spend_cap_minor": min_spend_cap_minor,
                "auto_top_up": auto_top_up,
                "auto_top_up_amount_minor": auto_top_up_amount_minor,
                "state": state,
            }
        )
        if paused_reason is not UNSET:
            field_dict["paused_reason"] = paused_reason
        if worst_case_overshoot_minor is not UNSET:
            field_dict["worst_case_overshoot_minor"] = worst_case_overshoot_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        balance_minor = d.pop("balance_minor")

        spend_cap_minor = d.pop("spend_cap_minor")

        spent_period_minor = d.pop("spent_period_minor")

        min_spend_cap_minor = d.pop("min_spend_cap_minor")

        auto_top_up = d.pop("auto_top_up")

        auto_top_up_amount_minor = d.pop("auto_top_up_amount_minor")

        state = CdnCreditState(d.pop("state"))

        paused_reason = d.pop("paused_reason", UNSET)

        worst_case_overshoot_minor = d.pop("worst_case_overshoot_minor", UNSET)

        cdn_credit = cls(
            currency=currency,
            balance_minor=balance_minor,
            spend_cap_minor=spend_cap_minor,
            spent_period_minor=spent_period_minor,
            min_spend_cap_minor=min_spend_cap_minor,
            auto_top_up=auto_top_up,
            auto_top_up_amount_minor=auto_top_up_amount_minor,
            state=state,
            paused_reason=paused_reason,
            worst_case_overshoot_minor=worst_case_overshoot_minor,
        )

        cdn_credit.additional_properties = d
        return cdn_credit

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
