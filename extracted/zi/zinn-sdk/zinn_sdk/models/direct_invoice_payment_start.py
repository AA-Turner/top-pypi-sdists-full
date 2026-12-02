from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DirectInvoicePaymentStart")


@_attrs_define
class DirectInvoicePaymentStart:
    """What the pay page needs to finish, whichever rail was chosen. Exactly one of `client_token` / `redirect_url` is set
    on a live payment; `settled` is true for a zero-total document that completed with no gateway at all.

        Attributes:
            status (str):
            settled (bool):
            amount_minor (int):
            currency (str):
            client_token (str | Unset): A card intent's client secret, for the browser SDK. It authorises confirming this
                one intent and nothing else.
            redirect_url (str | Unset): An approval page to send the payer to (PayPal, a crypto invoice).
            action_kind (str | Unset): `setup` means no card is on file and `client_token` is a **SetupIntent** secret —
                confirm it, then call `/confirm`. Anything else is a live charge's own action.
            setup_intent_id (str | Unset): The SetupIntent the card form is mounted against, echoed back for the `/confirm`
                call. An id, not a secret: the server re-reads it from the gateway and refuses it unless the gateway says it
                belongs to this invoice's payer.
            reason_code (str | Unset): On `/confirm` when `status` is `failed`: our classification of the decline (for
                example `insufficient_funds`), empty otherwise. Never the vendor's own text.
            reason_message (str | Unset): On `/confirm` when `status` is `failed`: one customer sentence saying why, in the
                `locale` query parameter's language. It names the bank only when the bank refused.
            methods (list[str] | Unset): On `/confirm` when `status` is `failed`: the other rails this invoice can be paid
                on (`stripe`, `paypal`, `nowpayments`, ...), so the page can offer another way.
    """

    status: str
    settled: bool
    amount_minor: int
    currency: str
    client_token: str | Unset = UNSET
    redirect_url: str | Unset = UNSET
    action_kind: str | Unset = UNSET
    setup_intent_id: str | Unset = UNSET
    reason_code: str | Unset = UNSET
    reason_message: str | Unset = UNSET
    methods: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        settled = self.settled

        amount_minor = self.amount_minor

        currency = self.currency

        client_token = self.client_token

        redirect_url = self.redirect_url

        action_kind = self.action_kind

        setup_intent_id = self.setup_intent_id

        reason_code = self.reason_code

        reason_message = self.reason_message

        methods: list[str] | Unset = UNSET
        if not isinstance(self.methods, Unset):
            methods = self.methods

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "settled": settled,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if client_token is not UNSET:
            field_dict["client_token"] = client_token
        if redirect_url is not UNSET:
            field_dict["redirect_url"] = redirect_url
        if action_kind is not UNSET:
            field_dict["action_kind"] = action_kind
        if setup_intent_id is not UNSET:
            field_dict["setup_intent_id"] = setup_intent_id
        if reason_code is not UNSET:
            field_dict["reason_code"] = reason_code
        if reason_message is not UNSET:
            field_dict["reason_message"] = reason_message
        if methods is not UNSET:
            field_dict["methods"] = methods

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        settled = d.pop("settled")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        client_token = d.pop("client_token", UNSET)

        redirect_url = d.pop("redirect_url", UNSET)

        action_kind = d.pop("action_kind", UNSET)

        setup_intent_id = d.pop("setup_intent_id", UNSET)

        reason_code = d.pop("reason_code", UNSET)

        reason_message = d.pop("reason_message", UNSET)

        methods = cast(list[str], d.pop("methods", UNSET))

        direct_invoice_payment_start = cls(
            status=status,
            settled=settled,
            amount_minor=amount_minor,
            currency=currency,
            client_token=client_token,
            redirect_url=redirect_url,
            action_kind=action_kind,
            setup_intent_id=setup_intent_id,
            reason_code=reason_code,
            reason_message=reason_message,
            methods=methods,
        )

        direct_invoice_payment_start.additional_properties = d
        return direct_invoice_payment_start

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
