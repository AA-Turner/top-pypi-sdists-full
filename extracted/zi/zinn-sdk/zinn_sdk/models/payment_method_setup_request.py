from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PaymentMethodSetupRequest")


@_attrs_define
class PaymentMethodSetupRequest:
    """Optional target organization; defaults to the caller's own.

    Attributes:
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        org_id (UUID | Unset): Organization to attach the mandate to. The caller must hold `billing.payment.manage` in
            **that** organization.
        for_trial (bool | Unset): Absent means false. The card-required free-trial step is asking. The SetupIntent then
            offers only the methods that can be charged off-session later (card, Link, SEPA Direct Debit, Revolut Pay,
            Amazon Pay … whichever of those the account can set up), because a method that cannot renew would save and still
            not start the trial. Without it every method the account offers is shown; those that cannot renew go to manual
            renewal. On `beginPayPalMandateSetup` it is ignored: new PayPal vault mandates are closed for every caller, the
            card-required trial included (409 `PAYPAL_VAULT_SAVE_CLOSED`, refusal `refusal.api.paypalVaultSaveClosed`); a
            plan renewing by PayPal uses its own PayPal Subscription approval instead.
    """

    accept_refund_terms: bool | Unset = UNSET
    org_id: UUID | Unset = UNSET
    for_trial: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accept_refund_terms = self.accept_refund_terms

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        for_trial = self.for_trial

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if for_trial is not UNSET:
            field_dict["for_trial"] = for_trial

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        for_trial = d.pop("for_trial", UNSET)

        payment_method_setup_request = cls(
            accept_refund_terms=accept_refund_terms,
            org_id=org_id,
            for_trial=for_trial,
        )

        payment_method_setup_request.additional_properties = d
        return payment_method_setup_request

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
