from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_plan_quote import SitePlanQuote


T = TypeVar("T", bound="SubscriptionPlanChangeResult")


@_attrs_define
class SubscriptionPlanChangeResult:
    """What the subscription plan change actually did. ⛔ Stated from what happened rather than from what was asked for:
    `charged_minor` is what the gateway captured and the slot figures are read back from the old and the new
    subscription rows.

    ⭐⭐ `slots_before` / `slots_after` exist because the worst outcome on this path is a change that answers `200` and
    silently does not take effect, and a status code cannot tell that apart from one that worked. They are the plan's
    `max_sites` entitlement as each `Subscription` row itself captured it — the same value the site-create path reads
    when the customer tries to use their new room.

    ⛔ `null` is a real answer and is **not** zero. A plan stating no `max_sites` has an *unknown* allowance; a plan
    selling unlimited sites is a third thing again, which is what the `*_unlimited` flags carry. A client that reads a
    null with the flag false must say "no stated limit" and must never draw a full meter.

        Attributes:
            plan_code (str): The plan this subscription is now on.
            plan_name (str): Its catalogue name, so a receipt can name it without a second lookup.
            plan_version_id (str): The priced version the new subscription carries.
            subscription_id (str): The **new** subscription. A plan change supersedes rather than mutates, because a
                subscription pins the exact version it was sold — so this id differs from the one in the request path, and a
                client holding the old one must replace it.
            order_id (str): The order the charge was raised against, or `""` when the change resulted in a credit and no
                order was minted.
            charged_minor (int): What was actually taken, in minor units.
            credited_minor (int): What was actually returned as account balance, in minor units.
            package_type (str): The vendor package type, read back after the move. `""` on our own fleet and `""` when the
                subscription entitles no site — there is no package to move.
            slots_before (int | None): The site allowance the subscription held before the change.
            slots_after (int | None): The site allowance it holds now.
            slots_before_unlimited (bool): The old plan sold unlimited sites, so `slots_before` is null by design.
            slots_after_unlimited (bool): The new plan sells unlimited sites, so `slots_after` is null by design.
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
    plan_name: str
    plan_version_id: str
    subscription_id: str
    order_id: str
    charged_minor: int
    credited_minor: int
    package_type: str
    slots_before: int | None
    slots_after: int | None
    slots_before_unlimited: bool
    slots_after_unlimited: bool
    quote: SitePlanQuote
    pay_order_id: str | Unset = UNSET
    paypal_approval_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_version_id = self.plan_version_id

        subscription_id = self.subscription_id

        order_id = self.order_id

        charged_minor = self.charged_minor

        credited_minor = self.credited_minor

        package_type = self.package_type

        slots_before: int | None
        slots_before = self.slots_before

        slots_after: int | None
        slots_after = self.slots_after

        slots_before_unlimited = self.slots_before_unlimited

        slots_after_unlimited = self.slots_after_unlimited

        quote = self.quote.to_dict()

        pay_order_id = self.pay_order_id

        paypal_approval_url = self.paypal_approval_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "plan_version_id": plan_version_id,
                "subscription_id": subscription_id,
                "order_id": order_id,
                "charged_minor": charged_minor,
                "credited_minor": credited_minor,
                "package_type": package_type,
                "slots_before": slots_before,
                "slots_after": slots_after,
                "slots_before_unlimited": slots_before_unlimited,
                "slots_after_unlimited": slots_after_unlimited,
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

        plan_name = d.pop("plan_name")

        plan_version_id = d.pop("plan_version_id")

        subscription_id = d.pop("subscription_id")

        order_id = d.pop("order_id")

        charged_minor = d.pop("charged_minor")

        credited_minor = d.pop("credited_minor")

        package_type = d.pop("package_type")

        def _parse_slots_before(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        slots_before = _parse_slots_before(d.pop("slots_before"))

        def _parse_slots_after(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        slots_after = _parse_slots_after(d.pop("slots_after"))

        slots_before_unlimited = d.pop("slots_before_unlimited")

        slots_after_unlimited = d.pop("slots_after_unlimited")

        quote = SitePlanQuote.from_dict(d.pop("quote"))

        pay_order_id = d.pop("pay_order_id", UNSET)

        paypal_approval_url = d.pop("paypal_approval_url", UNSET)

        subscription_plan_change_result = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_version_id=plan_version_id,
            subscription_id=subscription_id,
            order_id=order_id,
            charged_minor=charged_minor,
            credited_minor=credited_minor,
            package_type=package_type,
            slots_before=slots_before,
            slots_after=slots_after,
            slots_before_unlimited=slots_before_unlimited,
            slots_after_unlimited=slots_after_unlimited,
            quote=quote,
            pay_order_id=pay_order_id,
            paypal_approval_url=paypal_approval_url,
        )

        return subscription_plan_change_result
