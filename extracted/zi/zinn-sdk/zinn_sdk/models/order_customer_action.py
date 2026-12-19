from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_customer_action_kind import OrderCustomerActionKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrderCustomerAction")


@_attrs_define
class OrderCustomerAction:
    """Where a customer completes a payment that is waiting on them. Exactly one of `url` and `token` carries the answer: a
    hosted page the customer opens, or a client-side credential the gateway's browser SDK confirms with. A caller uses
    whichever is set.

        Attributes:
            kind (OrderCustomerActionKind): What the customer is being asked to do. `pay` — open a crypto invoice and send
                payment; `approve` — approve the payment in their PayPal account; `authenticate` — confirm the payment with
                their bank (3-D Secure).
            provider (str): The payments driver that owns this action (`nowpayments`, `paypal`, `stripe`).
            url (str | Unset): The hosted page to send the customer to, or `""` when this action is a credential instead.
                For crypto this is the NOWPayments invoice and it is **stable for the life of the order** — the same link every
                time it is asked for, because the confirming webhook is matched against that one invoice.
            token (str | Unset): A short-lived client-side credential for the gateway's browser SDK (Stripe's client
                secret), or `""`. Never stored by the platform — it is re-read from the gateway each time this endpoint is
                called, so it is always fresh.
            publishable_key (str | Unset): The Stripe publishable key of the account that owns `token`, to load Stripe.js
                with before calling `handleNextAction` (3-D Secure). Set only on a Stripe `authenticate` action: the platform's
                key for an intent on the platform's own account, the RESELLER's own publishable key (stored by its Stripe
                connect) for an intent on a reseller's account; `""` otherwise. A token with an empty key (a reseller that
                connected without its publishable key) cannot be completed in this browser, so the client tells the customer to
                contact support rather than loading Stripe.js against the wrong account.
    """

    kind: OrderCustomerActionKind
    provider: str
    url: str | Unset = UNSET
    token: str | Unset = UNSET
    publishable_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        provider = self.provider

        url = self.url

        token = self.token

        publishable_key = self.publishable_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "provider": provider,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if token is not UNSET:
            field_dict["token"] = token
        if publishable_key is not UNSET:
            field_dict["publishable_key"] = publishable_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = OrderCustomerActionKind(d.pop("kind"))

        provider = d.pop("provider")

        url = d.pop("url", UNSET)

        token = d.pop("token", UNSET)

        publishable_key = d.pop("publishable_key", UNSET)

        order_customer_action = cls(
            kind=kind,
            provider=provider,
            url=url,
            token=token,
            publishable_key=publishable_key,
        )

        order_customer_action.additional_properties = d
        return order_customer_action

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
