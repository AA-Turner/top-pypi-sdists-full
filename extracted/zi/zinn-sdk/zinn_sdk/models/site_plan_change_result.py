from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_plan_quote import SitePlanQuote


T = TypeVar("T", bound="SitePlanChangeResult")


@_attrs_define
class SitePlanChangeResult:
    """What the plan change actually did. ⛔ Stated from what happened rather than from what was asked for: `package_type`
    is read back from the vendor after the move, and `charged_minor` is what the gateway captured.

        Attributes:
            plan_code (str): The plan the site is now on.
            plan_version_id (str): The priced version the subscription now carries.
            package_type (str): The vendor package type, read back after the move.
            subscription_id (str): The subscription that was moved.
            order_id (str): The order the charge was raised against, or `""` when the change resulted in a credit and no
                order was minted.
            charged_minor (int): What was actually taken, in minor units.
            credited_minor (int): What was actually returned as account balance, in minor units.
            quote (SitePlanQuote): What a plan change costs, to the minor unit. ⛔ Every field is an integer in minor units
                (§2.8) — never a float, never a formatted string. `total_minor` is what will be taken and `credit_minor` is what
                will be returned as account balance; **at most one of them is ever non-zero**. They are reported separately
                rather than as one signed number because a screen that renders a negative total as a charge is a screen that
                took money for a refund.
            pay_order_id (str | Unset): P1-087: when this downgrade replaced an unpaid renewal, the unpaid order at the
                cheaper price to pay now (`POST /v1/orders/{id}/pay`); `""` otherwise. The subscription stays past due and its
                dunning ladder carries over unchanged (same past-due start, same rungs already climbed), so a downgrade never
                postpones a suspension.
            paypal_approval_url (str | Unset): P1-085: on a PayPal-billed subscription the change cancels the PayPal
                agreement FIRST (a refused cancel changes nothing: `refusal.planChange.paypalNotStopped`), supersedes, then
                opens a new agreement at the new price starting at the new period end. This is the PayPal page where the
                customer approves it; open it in the same tab. `""` when the subscription was not on PayPal or no agreement
                could be opened (it then renews by invoice). Abandoned, the replacement renews by invoice at the period end; it
                is never billed twice.
    """

    plan_code: str
    plan_version_id: str
    package_type: str
    subscription_id: str
    order_id: str
    charged_minor: int
    credited_minor: int
    quote: SitePlanQuote
    pay_order_id: str | Unset = UNSET
    paypal_approval_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_version_id = self.plan_version_id

        package_type = self.package_type

        subscription_id = self.subscription_id

        order_id = self.order_id

        charged_minor = self.charged_minor

        credited_minor = self.credited_minor

        quote = self.quote.to_dict()

        pay_order_id = self.pay_order_id

        paypal_approval_url = self.paypal_approval_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_version_id": plan_version_id,
                "package_type": package_type,
                "subscription_id": subscription_id,
                "order_id": order_id,
                "charged_minor": charged_minor,
                "credited_minor": credited_minor,
                "quote": quote,
            }
        )
        if pay_order_id is not UNSET:
            field_dict["pay_order_id"] = pay_order_id
        if paypal_approval_url is not UNSET:
            field_dict["paypal_approval_url"] = paypal_approval_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_plan_quote import SitePlanQuote  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_version_id = d.pop("plan_version_id")

        package_type = d.pop("package_type")

        subscription_id = d.pop("subscription_id")

        order_id = d.pop("order_id")

        charged_minor = d.pop("charged_minor")

        credited_minor = d.pop("credited_minor")

        quote = SitePlanQuote.from_dict(d.pop("quote"))

        pay_order_id = d.pop("pay_order_id", UNSET)

        paypal_approval_url = d.pop("paypal_approval_url", UNSET)

        site_plan_change_result = cls(
            plan_code=plan_code,
            plan_version_id=plan_version_id,
            package_type=package_type,
            subscription_id=subscription_id,
            order_id=order_id,
            charged_minor=charged_minor,
            credited_minor=credited_minor,
            quote=quote,
            pay_order_id=pay_order_id,
            paypal_approval_url=paypal_approval_url,
        )

        return site_plan_change_result
