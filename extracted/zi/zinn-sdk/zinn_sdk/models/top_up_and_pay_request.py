from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TopUpAndPayRequest")


@_attrs_define
class TopUpAndPayRequest:
    """
    Attributes:
        amount_minor (int): Credit to add, in the order's currency minor units; at least
            `PaymentOptions.top_up_and_pay.amount_minor`. Ignored on a repeated key (the first attempt's amount stands).
        idempotency_key (str): One per press; send the same key again after a 3-D Secure check.
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        payment_method_id (UUID | Unset): The saved card to charge; omitted = the primary card.
        renew_automatically (bool | Unset): As `payOrder.renew_automatically`; default true.
    """

    amount_minor: int
    idempotency_key: str
    accept_refund_terms: bool | Unset = UNSET
    payment_method_id: UUID | Unset = UNSET
    renew_automatically: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        idempotency_key = self.idempotency_key

        accept_refund_terms = self.accept_refund_terms

        payment_method_id: str | Unset = UNSET
        if not isinstance(self.payment_method_id, Unset):
            payment_method_id = str(self.payment_method_id)

        renew_automatically = self.renew_automatically

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "idempotency_key": idempotency_key,
            }
        )
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id
        if renew_automatically is not UNSET:
            field_dict["renew_automatically"] = renew_automatically

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        idempotency_key = d.pop("idempotency_key")

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        _payment_method_id = d.pop("payment_method_id", UNSET)
        payment_method_id: UUID | Unset
        if isinstance(_payment_method_id, Unset):
            payment_method_id = UNSET
        else:
            payment_method_id = UUID(_payment_method_id)

        renew_automatically = d.pop("renew_automatically", UNSET)

        top_up_and_pay_request = cls(
            amount_minor=amount_minor,
            idempotency_key=idempotency_key,
            accept_refund_terms=accept_refund_terms,
            payment_method_id=payment_method_id,
            renew_automatically=renew_automatically,
        )

        top_up_and_pay_request.additional_properties = d
        return top_up_and_pay_request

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
