from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_checkout_result_next import PublicCheckoutResultNext
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_warning import EmailWarning


T = TypeVar("T", bound="PublicCheckoutResult")


@_attrs_define
class PublicCheckoutResult:
    """
    Attributes:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        next_ (PublicCheckoutResultNext): What the client should do next. `payment` — the order exists and is
            `pending_payment`; nothing has been charged. `done` — the order totals **zero** and there is nothing to charge,
            so the customer is finished: this is what a free trial returns (owner ruling 2026-08-09 — a trial takes no card
            and starts immediately). It is keyed on the order TOTAL, not on the trial flag, because zero is zero however it
            got there and a payment step for nothing is a payment step for nothing.
        currency (str): ISO 4217 code of the placed order.
        subtotal_minor (int): The order's net amount, in minor units.
        tax_minor (int): The tax computed for `billing.country`, in minor units. A guest basket has no country, so this
            is the first moment the tax exists — show it.
        total_minor (int): What the order owes, tax included, in minor units. ⛔ Display THIS, never the basket total,
            which is pre-tax.
        email_warning (EmailWarning | None | Unset): Present (non-null) when the order went through with
            `email_warning_accepted`: the customer's inbox is full, so the confirmation e-mail may bounce until they clear
            it.
        status_token (str | Unset): ORDERCONF-1121. The capability that reads THIS order's real payment state back
            through `POST /v1/public/checkout/order-status`, which the confirmation page does before it says anything about
            the order. Opaque, signed by the engine; it reaches one order and carries no personal data. Keep it out of URLs.
        sign_in_url (str | Unset): P1-040. Only with `next: done`: a single-use sign-in link (valid 120 seconds) for the
            buyer of a zero-total order that settled in this call, so a $0 plan lands signed in. Empty when any gate refused
            it (an address already verified, a link already handed out for this person, an order that did not settle).
            Verify-after: the "verified" the link makes the identity provider say is not believed until the confirm e-mail
            is followed. A credential — never put it in a URL the page shows.
    """

    order_id: UUID
    org_id: UUID
    next_: PublicCheckoutResultNext
    currency: str
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    email_warning: EmailWarning | None | Unset = UNSET
    status_token: str | Unset = UNSET
    sign_in_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_warning import EmailWarning  # noqa: PLC0415

        order_id = str(self.order_id)

        org_id = str(self.org_id)

        next_ = self.next_.value

        currency = self.currency

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        email_warning: dict[str, Any] | None | Unset
        if isinstance(self.email_warning, Unset):
            email_warning = UNSET
        elif isinstance(self.email_warning, EmailWarning):
            email_warning = self.email_warning.to_dict()
        else:
            email_warning = self.email_warning

        status_token = self.status_token

        sign_in_url = self.sign_in_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "org_id": org_id,
                "next": next_,
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
            }
        )
        if email_warning is not UNSET:
            field_dict["email_warning"] = email_warning
        if status_token is not UNSET:
            field_dict["status_token"] = status_token
        if sign_in_url is not UNSET:
            field_dict["sign_in_url"] = sign_in_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_warning import EmailWarning  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        org_id = UUID(d.pop("org_id"))

        next_ = PublicCheckoutResultNext(d.pop("next"))

        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        def _parse_email_warning(data: object) -> EmailWarning | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                email_warning_type_0 = EmailWarning.from_dict(data)

                return email_warning_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailWarning | None | Unset, data)

        email_warning = _parse_email_warning(d.pop("email_warning", UNSET))

        status_token = d.pop("status_token", UNSET)

        sign_in_url = d.pop("sign_in_url", UNSET)

        public_checkout_result = cls(
            order_id=order_id,
            org_id=org_id,
            next_=next_,
            currency=currency,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            email_warning=email_warning,
            status_token=status_token,
            sign_in_url=sign_in_url,
        )

        public_checkout_result.additional_properties = d
        return public_checkout_result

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
