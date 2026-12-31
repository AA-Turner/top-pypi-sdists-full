from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.guest_payment_local_methods_item import GuestPaymentLocalMethodsItem
from ..models.partner_payment_direction import PartnerPaymentDirection
from ..models.partner_payment_rails_item import PartnerPaymentRailsItem
from ..models.partner_payment_status import PartnerPaymentStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.guest_payment_card_reuse import GuestPaymentCardReuse
    from ..models.partner_payment_labels import PartnerPaymentLabels
    from ..models.partner_payment_line import PartnerPaymentLine


T = TypeVar("T", bound="GuestPayment")


@_attrs_define
class GuestPayment:
    """The guest checkout pay step's summary (the partner page's shape plus the card offer).

    Attributes:
        order (str): The order's human reference.
        status (PartnerPaymentStatus):
        partner (str):
        currency (str):
        lines (list[PartnerPaymentLine]):
        subtotal (str):
        tax (str):
        total (str):
        total_minor (int):
        rails (list[PartnerPaymentRailsItem]):
        return_url (str): Set once paid; empty otherwise.
        cancel_url (str): Set while payable; empty once paid.
        labels (PartnerPaymentLabels):
        locale (str):
        direction (PartnerPaymentDirection):
        billing_country (str): The order's billing country (ISO 3166-1 alpha-2, upper case), or empty when the order
            holds none. Only the two-letter code — the card form opens on it rather than guessing from the IP. Never an
            address.
        card_reuse (GuestPaymentCardReuse):
        paypal_currency (str | Unset): PAYPALCARDS r4. The currency PayPal CHARGES this order in (ISO 4217, upper case):
            the order's own currency when PayPal takes it, USD when it does not (e.g. an AED order). The page asks PayPal's
            eligibility (PayPal button, card through PayPal) in this currency. Empty when PayPal is not offered.
        renewal_choice (bool | Unset): Whether the page asks how this order renews. `false` for an order on a plan the
            customer already has (its bill, time paid ahead, an outstanding balance): paying it never changes how that plan
            renews.
        card_check (bool | Unset): `true` for a free order that waits until its account confirms a card (a network
            linked to abuse before). `POST /v1/public/checkout/pay` then opens the card form; the card is saved, nothing is
            charged and the order starts.
        paypal_subscription (bool | Unset): Whether "Renew automatically" + PayPal can be ONE PayPal subscription for
            this order (PayPal offered, the market lets PayPal renew, exactly one plain recurring line, and that line
            creates the plan PayPal will renew). When true, `POST /v1/public/checkout/pay` with `{rail: "paypal",
            renew_automatically: true}` answers a `redirect_url` to PayPal's approval page (`action_kind:
            paypal_subscription`) and the signed activation webhook settles the order; otherwise PayPal is a one-time
            payment renewed by hand. `{rail: "paypal_card"}` (M08) opens PayPal's card form order, always one-time.
        local_methods (list[GuestPaymentLocalMethodsItem] | Unset): PAYPALCARDS r13. The bank methods PayPal can pay
            this order with (iDEAL, Bancontact, EPS for a EUR order; BLIK, Przelewy24 for a PLN order; none for any other
            currency or when PayPal is not offered). `POST /v1/public/checkout/pay` with `{rail: "paypal", local_method:
            "<method>"}` answers `status: bank_approval_required`, `action_kind: paypal_bank` and a `redirect_url` to the
            bank's page (no `paypal_order_id`). The bank returns the payer to this pay page with
            `?paypal_bank=return&token=<PayPal order id>` (the page then posts `{paypal_order_id}`) or
            `?paypal_bank=cancel`. Always one-time; the signed capture webhook settles it.
    """

    order: str
    status: PartnerPaymentStatus
    partner: str
    currency: str
    lines: list[PartnerPaymentLine]
    subtotal: str
    tax: str
    total: str
    total_minor: int
    rails: list[PartnerPaymentRailsItem]
    return_url: str
    cancel_url: str
    labels: PartnerPaymentLabels
    locale: str
    direction: PartnerPaymentDirection
    billing_country: str
    card_reuse: GuestPaymentCardReuse
    paypal_currency: str | Unset = UNSET
    renewal_choice: bool | Unset = UNSET
    card_check: bool | Unset = UNSET
    paypal_subscription: bool | Unset = UNSET
    local_methods: list[GuestPaymentLocalMethodsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order = self.order

        status = self.status.value

        partner = self.partner

        currency = self.currency

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        subtotal = self.subtotal

        tax = self.tax

        total = self.total

        total_minor = self.total_minor

        rails = []
        for rails_item_data in self.rails:
            rails_item = rails_item_data.value
            rails.append(rails_item)

        return_url = self.return_url

        cancel_url = self.cancel_url

        labels = self.labels.to_dict()

        locale = self.locale

        direction = self.direction.value

        billing_country = self.billing_country

        card_reuse = self.card_reuse.to_dict()

        paypal_currency = self.paypal_currency

        renewal_choice = self.renewal_choice

        card_check = self.card_check

        paypal_subscription = self.paypal_subscription

        local_methods: list[str] | Unset = UNSET
        if not isinstance(self.local_methods, Unset):
            local_methods = []
            for local_methods_item_data in self.local_methods:
                local_methods_item = local_methods_item_data.value
                local_methods.append(local_methods_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order": order,
                "status": status,
                "partner": partner,
                "currency": currency,
                "lines": lines,
                "subtotal": subtotal,
                "tax": tax,
                "total": total,
                "total_minor": total_minor,
                "rails": rails,
                "return_url": return_url,
                "cancel_url": cancel_url,
                "labels": labels,
                "locale": locale,
                "direction": direction,
                "billing_country": billing_country,
                "card_reuse": card_reuse,
            }
        )
        if paypal_currency is not UNSET:
            field_dict["paypal_currency"] = paypal_currency
        if renewal_choice is not UNSET:
            field_dict["renewal_choice"] = renewal_choice
        if card_check is not UNSET:
            field_dict["card_check"] = card_check
        if paypal_subscription is not UNSET:
            field_dict["paypal_subscription"] = paypal_subscription
        if local_methods is not UNSET:
            field_dict["local_methods"] = local_methods

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.guest_payment_card_reuse import GuestPaymentCardReuse  # noqa: PLC0415
        from ..models.partner_payment_labels import PartnerPaymentLabels  # noqa: PLC0415
        from ..models.partner_payment_line import PartnerPaymentLine  # noqa: PLC0415

        d = dict(src_dict)
        order = d.pop("order")

        status = PartnerPaymentStatus(d.pop("status"))

        partner = d.pop("partner")

        currency = d.pop("currency")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = PartnerPaymentLine.from_dict(lines_item_data)

            lines.append(lines_item)

        subtotal = d.pop("subtotal")

        tax = d.pop("tax")

        total = d.pop("total")

        total_minor = d.pop("total_minor")

        rails = []
        _rails = d.pop("rails")
        for rails_item_data in _rails:
            rails_item = PartnerPaymentRailsItem(rails_item_data)

            rails.append(rails_item)

        return_url = d.pop("return_url")

        cancel_url = d.pop("cancel_url")

        labels = PartnerPaymentLabels.from_dict(d.pop("labels"))

        locale = d.pop("locale")

        direction = PartnerPaymentDirection(d.pop("direction"))

        billing_country = d.pop("billing_country")

        card_reuse = GuestPaymentCardReuse.from_dict(d.pop("card_reuse"))

        paypal_currency = d.pop("paypal_currency", UNSET)

        renewal_choice = d.pop("renewal_choice", UNSET)

        card_check = d.pop("card_check", UNSET)

        paypal_subscription = d.pop("paypal_subscription", UNSET)

        _local_methods = d.pop("local_methods", UNSET)
        local_methods: list[GuestPaymentLocalMethodsItem] | Unset = UNSET
        if _local_methods is not UNSET:
            local_methods = []
            for local_methods_item_data in _local_methods:
                local_methods_item = GuestPaymentLocalMethodsItem(local_methods_item_data)

                local_methods.append(local_methods_item)

        guest_payment = cls(
            order=order,
            status=status,
            partner=partner,
            currency=currency,
            lines=lines,
            subtotal=subtotal,
            tax=tax,
            total=total,
            total_minor=total_minor,
            rails=rails,
            return_url=return_url,
            cancel_url=cancel_url,
            labels=labels,
            locale=locale,
            direction=direction,
            billing_country=billing_country,
            card_reuse=card_reuse,
            paypal_currency=paypal_currency,
            renewal_choice=renewal_choice,
            card_check=card_check,
            paypal_subscription=paypal_subscription,
            local_methods=local_methods,
        )

        guest_payment.additional_properties = d
        return guest_payment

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
