from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_payment_direction import PartnerPaymentDirection
from ..models.partner_payment_rails_item import PartnerPaymentRailsItem
from ..models.partner_payment_status import PartnerPaymentStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_payment_labels import PartnerPaymentLabels
    from ..models.partner_payment_line import PartnerPaymentLine


T = TypeVar("T", bound="PartnerPayment")


@_attrs_define
class PartnerPayment:
    """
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
        paypal_currency (str | Unset): PAYPALCARDS r4. The currency PayPal CHARGES this order in (ISO 4217, upper case):
            the order's own currency when PayPal takes it, USD when it does not (e.g. an AED order). The page asks PayPal's
            eligibility (PayPal button, card through PayPal) in this currency. Empty when PayPal is not offered.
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
    paypal_currency: str | Unset = UNSET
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

        paypal_currency = self.paypal_currency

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
            }
        )
        if paypal_currency is not UNSET:
            field_dict["paypal_currency"] = paypal_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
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

        paypal_currency = d.pop("paypal_currency", UNSET)

        partner_payment = cls(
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
            paypal_currency=paypal_currency,
        )

        partner_payment.additional_properties = d
        return partner_payment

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
