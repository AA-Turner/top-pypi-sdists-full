from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_proof_kind import MarketplacePayoutProofKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutMethodProof")


@_attrs_define
class MarketplacePayoutMethodProof:
    """
    Attributes:
        proof_kind (MarketplacePayoutProofKind): How ownership of the destination was shown. ⛔ Crypto is the honest
            exception and is recorded as one: docs/82 §7c states that *no document can prove wallet ownership*, so a signed
            message or a micro-transaction genuinely proves it, and a self-declared address is accepted as proportionate
            **given the change control** — with which one was used stored rather than assumed. `not_required` is account
            credit alone, which never leaves the platform. Since 2026-10-25 (owner: PayPal, bank via Stripe, crypto via
            NOWPayments only) new destinations use `email_link` (PayPal and crypto — the seller opens a link we sent to that
            address) or `provider_onboarding` (bank — Stripe's hosted onboarding); the older kinds remain only on historical
            rows.
        proof_document_id (UUID | Unset): Required when the proof is a document.
        proof_reference (str | Unset): Required for every non-document proof — the signed message, the transaction, or
            the account to check.
    """

    proof_kind: MarketplacePayoutProofKind
    proof_document_id: UUID | Unset = UNSET
    proof_reference: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        proof_kind = self.proof_kind.value

        proof_document_id: str | Unset = UNSET
        if not isinstance(self.proof_document_id, Unset):
            proof_document_id = str(self.proof_document_id)

        proof_reference = self.proof_reference

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "proof_kind": proof_kind,
            }
        )
        if proof_document_id is not UNSET:
            field_dict["proof_document_id"] = proof_document_id
        if proof_reference is not UNSET:
            field_dict["proof_reference"] = proof_reference

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        proof_kind = MarketplacePayoutProofKind(d.pop("proof_kind"))

        _proof_document_id = d.pop("proof_document_id", UNSET)
        proof_document_id: UUID | Unset
        if isinstance(_proof_document_id, Unset):
            proof_document_id = UNSET
        else:
            proof_document_id = UUID(_proof_document_id)

        proof_reference = d.pop("proof_reference", UNSET)

        marketplace_payout_method_proof = cls(
            proof_kind=proof_kind,
            proof_document_id=proof_document_id,
            proof_reference=proof_reference,
        )

        marketplace_payout_method_proof.additional_properties = d
        return marketplace_payout_method_proof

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
