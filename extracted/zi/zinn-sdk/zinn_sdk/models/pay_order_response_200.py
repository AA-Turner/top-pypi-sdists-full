from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_existing_plan_renewal_type_1 import OrderExistingPlanRenewalType1
from ..models.order_existing_plan_renewal_type_2_type_1 import OrderExistingPlanRenewalType2Type1
from ..models.order_existing_plan_renewal_type_3_type_1 import OrderExistingPlanRenewalType3Type1
from ..models.order_status import OrderStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.order_line import OrderLine
    from ..models.order_renewal_preview import OrderRenewalPreview
    from ..models.pay_order_response_200_customer_action import PayOrderResponse200CustomerAction
    from ..models.payment import Payment
    from ..models.payment_coverage import PaymentCoverage
    from ..models.payment_failure import PaymentFailure


T = TypeVar("T", bound="PayOrderResponse200")


@_attrs_define
class PayOrderResponse200:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        human_ref (str): Human-friendly order reference. Example: ZD-ORD-3F9A1C2B.
        status (OrderStatus): An order's lifecycle state.
        currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
        subtotal_minor (int):
        tax_minor (int):
        discount_minor (int):
        total_minor (int):
        created_at (datetime.datetime):
        lines (list[OrderLine]):
        payments (list[Payment]):
        credit_applied_minor (int | Unset): Account credit that pays first if the customer pays this order now (the card
            door's own rule, read from the wallet on the server). 0 when the order is not awaiting payment or opted out of
            credit. Returned by `getOrder` only.
        amount_due_minor (int | Unset): What paying this order now charges the rail: `total_minor` less
            `credit_applied_minor`. Returned by `getOrder` only.
        billing_country (None | str | Unset):
        placed_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | Unset):
        use_credit (bool | Unset): The customer's checkout choice to let **account credit pay first** (row 1106#49), as
            stored on the order. `false` means the balance is never drawn for this order: every payment press charges the
            chosen rail the whole total, so a client must not offer "Pay with balance" for it, nor say the balance covers
            it. Always present on output; orders from before the choice existed read `true`.
        partner (None | str | Unset): The partner whose checkout placed this order (its slug, e.g. `pbn-v1`), or `null`
            for our own checkout. We are the seller either way; this is the sales channel only, so a client can say where
            the order was placed.
        partner_stale (bool | Unset): `true` for a partner-placed order still unpaid (`pending_payment` or
            `payment_failed`) 30 or more days after it was placed. A client shows it as an old partner order the customer
            may pay or cancel, and must not count it in a "you owe" total or banner. Always `false` for our own checkout.
        partner_pay_url (None | str | Unset): The partner's own page where the customer pays this order, as the partner
            set it with `setPartnerOrderPayUrl`. Present only on a partner-placed order still unpaid (`pending_payment` or
            `payment_failed`); `null` otherwise or when the partner sent none. A client links it as "Pay on your partner's
            site".
        coverage (None | PaymentCoverage | Unset): What paying this order buys, said BEFORE the customer pays: the
            subscription period it covers, the periods still owed after it, and whether the services come back. Present only
            on an UNPAID order that pays for subscription time (a renewal, a prepayment or a pay-everything order); `null`
            otherwise.
        payment_failure (None | PaymentFailure | Unset): Present only on an unpaid order (`pending_payment` /
            `payment_failed`) whose latest payment attempt FAILED; `null` otherwise. Says why, so the customer is told
            plainly and offered another card, a retry or another way to pay (row 1108#29).
        renewal (None | OrderRenewalPreview | Unset): When the plan this order buys first renews and what that renewal
            will charge, if the order were paid now: the card payment step says it beside "Renew automatically".
            `amount_minor` is the GROSS renewal (the plan's per-period price, no first-period discount, plus tax at the
            buyer's stored profile), in integer minor units. Present only on an UNPAID order with one recurring hosting plan
            date and currency; `null` otherwise (no plan, a renewal order, or lines that renew apart). Computed on one order
            (`GET /v1/orders/{orderId}` and the checkout responses); always `null` in the `GET /v1/orders` list, which pages
            many orders.
        existing_plan_renewal (None | OrderExistingPlanRenewalType1 | OrderExistingPlanRenewalType2Type1 |
            OrderExistingPlanRenewalType3Type1 | Unset): Set only on an UNPAID order that renews a plan the customer already
            has, pays it ahead or pays what is still owed on it: `automatic` when that plan is charged by itself at each
            renewal, `manual` when it is not (it is invoiced each period, or it was cancelled at the end of its term).
            Paying the order never changes this, so the payment window offers no "renew automatically" on a `manual` one and
            no renewing PayPal agreement on either. `null` for every other order, and always `null` in the `GET /v1/orders`
            list.
        paypal_renewal (bool | None | Unset): Whether PayPal may renew what this UNPAID order buys: the decision `POST
            /v1/orders/{orderId}/paypal-subscription` makes, so the payment window offers "renew automatically with PayPal"
            only on `true`. `false` when the order creates no plan that would carry the agreement (time paid ahead, an
            outstanding balance, a renewal bill, an extra, a statement, a domain), covers several periods, is discounted for
            its first period, or its market or currency has no PayPal renewals: PayPal is then a one-time payment. `null` on
            every order that is not waiting for payment and in the `GET /v1/orders` list.
        customer_action (PayOrderResponse200CustomerAction | Unset): Present only when the attempt needs the customer to
            finish it in a browser (PayPal approval, a crypto invoice, a 3-D Secure step). Short-lived and never stored —
            request it again rather than keeping it.
    """

    id: UUID
    org_id: UUID
    human_ref: str
    status: OrderStatus
    currency: str
    subtotal_minor: int
    tax_minor: int
    discount_minor: int
    total_minor: int
    created_at: datetime.datetime
    lines: list[OrderLine]
    payments: list[Payment]
    credit_applied_minor: int | Unset = UNSET
    amount_due_minor: int | Unset = UNSET
    billing_country: None | str | Unset = UNSET
    placed_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    use_credit: bool | Unset = UNSET
    partner: None | str | Unset = UNSET
    partner_stale: bool | Unset = UNSET
    partner_pay_url: None | str | Unset = UNSET
    coverage: None | PaymentCoverage | Unset = UNSET
    payment_failure: None | PaymentFailure | Unset = UNSET
    renewal: None | OrderRenewalPreview | Unset = UNSET
    existing_plan_renewal: (
        None
        | OrderExistingPlanRenewalType1
        | OrderExistingPlanRenewalType2Type1
        | OrderExistingPlanRenewalType3Type1
        | Unset
    ) = UNSET
    paypal_renewal: bool | None | Unset = UNSET
    customer_action: PayOrderResponse200CustomerAction | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.order_renewal_preview import OrderRenewalPreview  # noqa: PLC0415
        from ..models.payment_coverage import PaymentCoverage  # noqa: PLC0415
        from ..models.payment_failure import PaymentFailure  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        human_ref = self.human_ref

        status = self.status.value

        currency = self.currency

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        discount_minor = self.discount_minor

        total_minor = self.total_minor

        created_at = self.created_at.isoformat()

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        payments = []
        for payments_item_data in self.payments:
            payments_item = payments_item_data.to_dict()
            payments.append(payments_item)

        credit_applied_minor = self.credit_applied_minor

        amount_due_minor = self.amount_due_minor

        billing_country: None | str | Unset
        if isinstance(self.billing_country, Unset):
            billing_country = UNSET
        else:
            billing_country = self.billing_country

        placed_at: None | str | Unset
        if isinstance(self.placed_at, Unset):
            placed_at = UNSET
        elif isinstance(self.placed_at, datetime.datetime):
            placed_at = self.placed_at.isoformat()
        else:
            placed_at = self.placed_at

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        use_credit = self.use_credit

        partner: None | str | Unset
        if isinstance(self.partner, Unset):
            partner = UNSET
        else:
            partner = self.partner

        partner_stale = self.partner_stale

        partner_pay_url: None | str | Unset
        if isinstance(self.partner_pay_url, Unset):
            partner_pay_url = UNSET
        else:
            partner_pay_url = self.partner_pay_url

        coverage: dict[str, Any] | None | Unset
        if isinstance(self.coverage, Unset):
            coverage = UNSET
        elif isinstance(self.coverage, PaymentCoverage):
            coverage = self.coverage.to_dict()
        else:
            coverage = self.coverage

        payment_failure: dict[str, Any] | None | Unset
        if isinstance(self.payment_failure, Unset):
            payment_failure = UNSET
        elif isinstance(self.payment_failure, PaymentFailure):
            payment_failure = self.payment_failure.to_dict()
        else:
            payment_failure = self.payment_failure

        renewal: dict[str, Any] | None | Unset
        if isinstance(self.renewal, Unset):
            renewal = UNSET
        elif isinstance(self.renewal, OrderRenewalPreview):
            renewal = self.renewal.to_dict()
        else:
            renewal = self.renewal

        existing_plan_renewal: None | str | Unset
        if isinstance(self.existing_plan_renewal, Unset):
            existing_plan_renewal = UNSET
        elif isinstance(self.existing_plan_renewal, OrderExistingPlanRenewalType1):
            existing_plan_renewal = self.existing_plan_renewal.value
        elif isinstance(self.existing_plan_renewal, OrderExistingPlanRenewalType2Type1):
            existing_plan_renewal = self.existing_plan_renewal.value
        elif isinstance(self.existing_plan_renewal, OrderExistingPlanRenewalType3Type1):
            existing_plan_renewal = self.existing_plan_renewal.value
        else:
            existing_plan_renewal = self.existing_plan_renewal

        paypal_renewal: bool | None | Unset
        if isinstance(self.paypal_renewal, Unset):
            paypal_renewal = UNSET
        else:
            paypal_renewal = self.paypal_renewal

        customer_action: dict[str, Any] | Unset = UNSET
        if not isinstance(self.customer_action, Unset):
            customer_action = self.customer_action.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "human_ref": human_ref,
                "status": status,
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "discount_minor": discount_minor,
                "total_minor": total_minor,
                "created_at": created_at,
                "lines": lines,
                "payments": payments,
            }
        )
        if credit_applied_minor is not UNSET:
            field_dict["credit_applied_minor"] = credit_applied_minor
        if amount_due_minor is not UNSET:
            field_dict["amount_due_minor"] = amount_due_minor
        if billing_country is not UNSET:
            field_dict["billing_country"] = billing_country
        if placed_at is not UNSET:
            field_dict["placed_at"] = placed_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if use_credit is not UNSET:
            field_dict["use_credit"] = use_credit
        if partner is not UNSET:
            field_dict["partner"] = partner
        if partner_stale is not UNSET:
            field_dict["partner_stale"] = partner_stale
        if partner_pay_url is not UNSET:
            field_dict["partner_pay_url"] = partner_pay_url
        if coverage is not UNSET:
            field_dict["coverage"] = coverage
        if payment_failure is not UNSET:
            field_dict["payment_failure"] = payment_failure
        if renewal is not UNSET:
            field_dict["renewal"] = renewal
        if existing_plan_renewal is not UNSET:
            field_dict["existing_plan_renewal"] = existing_plan_renewal
        if paypal_renewal is not UNSET:
            field_dict["paypal_renewal"] = paypal_renewal
        if customer_action is not UNSET:
            field_dict["customer_action"] = customer_action

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_line import OrderLine  # noqa: PLC0415
        from ..models.order_renewal_preview import OrderRenewalPreview  # noqa: PLC0415
        from ..models.pay_order_response_200_customer_action import PayOrderResponse200CustomerAction  # noqa: PLC0415
        from ..models.payment import Payment  # noqa: PLC0415
        from ..models.payment_coverage import PaymentCoverage  # noqa: PLC0415
        from ..models.payment_failure import PaymentFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        human_ref = d.pop("human_ref")

        status = OrderStatus(d.pop("status"))

        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        discount_minor = d.pop("discount_minor")

        total_minor = d.pop("total_minor")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = OrderLine.from_dict(lines_item_data)

            lines.append(lines_item)

        payments = []
        _payments = d.pop("payments")
        for payments_item_data in _payments:
            payments_item = Payment.from_dict(payments_item_data)

            payments.append(payments_item)

        credit_applied_minor = d.pop("credit_applied_minor", UNSET)

        amount_due_minor = d.pop("amount_due_minor", UNSET)

        def _parse_billing_country(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        billing_country = _parse_billing_country(d.pop("billing_country", UNSET))

        def _parse_placed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                placed_at_type_0 = datetime.datetime.fromisoformat(data)

                return placed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        placed_at = _parse_placed_at(d.pop("placed_at", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        use_credit = d.pop("use_credit", UNSET)

        def _parse_partner(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        partner = _parse_partner(d.pop("partner", UNSET))

        partner_stale = d.pop("partner_stale", UNSET)

        def _parse_partner_pay_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        partner_pay_url = _parse_partner_pay_url(d.pop("partner_pay_url", UNSET))

        def _parse_coverage(data: object) -> None | PaymentCoverage | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                coverage_type_0 = PaymentCoverage.from_dict(data)

                return coverage_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PaymentCoverage | Unset, data)

        coverage = _parse_coverage(d.pop("coverage", UNSET))

        def _parse_payment_failure(data: object) -> None | PaymentFailure | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                payment_failure_type_0 = PaymentFailure.from_dict(data)

                return payment_failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PaymentFailure | Unset, data)

        payment_failure = _parse_payment_failure(d.pop("payment_failure", UNSET))

        def _parse_renewal(data: object) -> None | OrderRenewalPreview | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renewal_type_0 = OrderRenewalPreview.from_dict(data)

                return renewal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrderRenewalPreview | Unset, data)

        renewal = _parse_renewal(d.pop("renewal", UNSET))

        def _parse_existing_plan_renewal(
            data: object,
        ) -> (
            None
            | OrderExistingPlanRenewalType1
            | OrderExistingPlanRenewalType2Type1
            | OrderExistingPlanRenewalType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                existing_plan_renewal_type_1 = OrderExistingPlanRenewalType1(data)

                return existing_plan_renewal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                existing_plan_renewal_type_2_type_1 = OrderExistingPlanRenewalType2Type1(data)

                return existing_plan_renewal_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                existing_plan_renewal_type_3_type_1 = OrderExistingPlanRenewalType3Type1(data)

                return existing_plan_renewal_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | OrderExistingPlanRenewalType1
                | OrderExistingPlanRenewalType2Type1
                | OrderExistingPlanRenewalType3Type1
                | Unset,
                data,
            )

        existing_plan_renewal = _parse_existing_plan_renewal(d.pop("existing_plan_renewal", UNSET))

        def _parse_paypal_renewal(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        paypal_renewal = _parse_paypal_renewal(d.pop("paypal_renewal", UNSET))

        _customer_action = d.pop("customer_action", UNSET)
        customer_action: PayOrderResponse200CustomerAction | Unset
        if isinstance(_customer_action, Unset):
            customer_action = UNSET
        else:
            customer_action = PayOrderResponse200CustomerAction.from_dict(_customer_action)

        pay_order_response_200 = cls(
            id=id,
            org_id=org_id,
            human_ref=human_ref,
            status=status,
            currency=currency,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            discount_minor=discount_minor,
            total_minor=total_minor,
            created_at=created_at,
            lines=lines,
            payments=payments,
            credit_applied_minor=credit_applied_minor,
            amount_due_minor=amount_due_minor,
            billing_country=billing_country,
            placed_at=placed_at,
            updated_at=updated_at,
            use_credit=use_credit,
            partner=partner,
            partner_stale=partner_stale,
            partner_pay_url=partner_pay_url,
            coverage=coverage,
            payment_failure=payment_failure,
            renewal=renewal,
            existing_plan_renewal=existing_plan_renewal,
            paypal_renewal=paypal_renewal,
            customer_action=customer_action,
        )

        pay_order_response_200.additional_properties = d
        return pay_order_response_200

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
