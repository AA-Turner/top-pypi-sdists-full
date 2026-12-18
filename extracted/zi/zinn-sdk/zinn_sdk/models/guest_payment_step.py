from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GuestPaymentStep")


@_attrs_define
class GuestPaymentStep:
    """The guest checkout pay step's next step (the partner step plus the sign-in link).

    Attributes:
        status (str):
        settled (bool):
        client_token (str): A card-form client secret for the browser SDK, when one is needed.
        setup_intent_id (str):
        redirect_url (str): Where to send the browser to approve the payment on a rail that finishes off-site — a crypto
            invoice today. Empty on the card and PayPal rails, both of which finish on this page.
        action_kind (str):
        paypal_order_id (str): The PayPal order the browser's SDK attaches to, on the PayPal rail. Minted by us — an id
            a client invents is refused by the gateway, not honoured.
        rail (str): Which rail this step belongs to (`stripe`, `paypal`, `nowpayments`).
        return_url (str): The partner URL to send the browser to, once paid.
        reason_code (str): On `payment_failed`, the decline class of the newest failed attempt (`bank_declined`,
            `insufficient_funds`, `limit`, `authentication`, `card_expired`, `card_unusable`, `card_details`, `processing`,
            `unknown`, …); "" otherwise.
        reason_message (str): On `payment_failed`, the sentence to show the payer for `reason_code`, in the `locale` the
            request named. It names the bank's reason only when the bank gave one and never blames the bank for a refusal
            that was not the bank's; "" otherwise.
        methods (list[str]): On `payment_failed`, the rails this order can still be paid on (the same list as `GET` →
            `rails`), so the payer can try another way; empty otherwise.
        sign_in_url (str): A single-use, 120-second sign-in link, only once the order is paid; "" otherwise. Follow it
            at once; never store or log it.
    """

    status: str
    settled: bool
    client_token: str
    setup_intent_id: str
    redirect_url: str
    action_kind: str
    paypal_order_id: str
    rail: str
    return_url: str
    reason_code: str
    reason_message: str
    methods: list[str]
    sign_in_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        settled = self.settled

        client_token = self.client_token

        setup_intent_id = self.setup_intent_id

        redirect_url = self.redirect_url

        action_kind = self.action_kind

        paypal_order_id = self.paypal_order_id

        rail = self.rail

        return_url = self.return_url

        reason_code = self.reason_code

        reason_message = self.reason_message

        methods = self.methods

        sign_in_url = self.sign_in_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "settled": settled,
                "client_token": client_token,
                "setup_intent_id": setup_intent_id,
                "redirect_url": redirect_url,
                "action_kind": action_kind,
                "paypal_order_id": paypal_order_id,
                "rail": rail,
                "return_url": return_url,
                "reason_code": reason_code,
                "reason_message": reason_message,
                "methods": methods,
                "sign_in_url": sign_in_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        settled = d.pop("settled")

        client_token = d.pop("client_token")

        setup_intent_id = d.pop("setup_intent_id")

        redirect_url = d.pop("redirect_url")

        action_kind = d.pop("action_kind")

        paypal_order_id = d.pop("paypal_order_id")

        rail = d.pop("rail")

        return_url = d.pop("return_url")

        reason_code = d.pop("reason_code")

        reason_message = d.pop("reason_message")

        methods = cast(list[str], d.pop("methods"))

        sign_in_url = d.pop("sign_in_url")

        guest_payment_step = cls(
            status=status,
            settled=settled,
            client_token=client_token,
            setup_intent_id=setup_intent_id,
            redirect_url=redirect_url,
            action_kind=action_kind,
            paypal_order_id=paypal_order_id,
            rail=rail,
            return_url=return_url,
            reason_code=reason_code,
            reason_message=reason_message,
            methods=methods,
            sign_in_url=sign_in_url,
        )

        guest_payment_step.additional_properties = d
        return guest_payment_step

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
