from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.refund_eligibility_reason_code import RefundEligibilityReasonCode
from ..models.refund_policy_class import RefundPolicyClass

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="RefundEligibility")


@_attrs_define
class RefundEligibility:
    """The refund policy's decision for an order (a preview, not stored).

    Attributes:
        eligible (bool):
        policy_class (RefundPolicyClass): How the refund policy classified a request (captured at request time).
        requires_approval (bool):
        auto_approved (bool): Eligible and needs no human — the money-back path issues immediately.
        amount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        reason (str): A customer-safe explanation of the decision.
        reason_code (RefundEligibilityReasonCode): Which refund rule decided (owner ruling 2026-11-28). `domains_final`:
            domain registrations are never refunded. `being_completed`: a held or still-delivering order is not refundable.
            `cloud_excluded`: cloud servers are never refunded. `ai_usage_excluded`: pay-as-you-go AI usage is never
            refunded (owner ruling 2026-11-28, 12:0xZ). `already_used`: the customer already used the 30-day money-back for
            this product family (one use per customer per family). Clients render this code, not `reason`.
        product_family (str): The money-back product family the decision is about (for example `website_hosting`,
            `pbn_hosting`, `reseller_hosting`); empty when no family applies.
    """

    eligible: bool
    policy_class: RefundPolicyClass
    requires_approval: bool
    auto_approved: bool
    amount: MoneyAmount
    reason: str
    reason_code: RefundEligibilityReasonCode
    product_family: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        policy_class = self.policy_class.value

        requires_approval = self.requires_approval

        auto_approved = self.auto_approved

        amount = self.amount.to_dict()

        reason = self.reason

        reason_code = self.reason_code.value

        product_family = self.product_family

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "policy_class": policy_class,
                "requires_approval": requires_approval,
                "auto_approved": auto_approved,
                "amount": amount,
                "reason": reason,
                "reason_code": reason_code,
                "product_family": product_family,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        eligible = d.pop("eligible")

        policy_class = RefundPolicyClass(d.pop("policy_class"))

        requires_approval = d.pop("requires_approval")

        auto_approved = d.pop("auto_approved")

        amount = MoneyAmount.from_dict(d.pop("amount"))

        reason = d.pop("reason")

        reason_code = RefundEligibilityReasonCode(d.pop("reason_code"))

        product_family = d.pop("product_family")

        refund_eligibility = cls(
            eligible=eligible,
            policy_class=policy_class,
            requires_approval=requires_approval,
            auto_approved=auto_approved,
            amount=amount,
            reason=reason,
            reason_code=reason_code,
            product_family=product_family,
        )

        refund_eligibility.additional_properties = d
        return refund_eligibility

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
