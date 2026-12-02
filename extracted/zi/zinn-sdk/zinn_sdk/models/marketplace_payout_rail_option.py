from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_proof_kind import MarketplacePayoutProofKind
from ..models.marketplace_payout_rail_option_payout_mode import MarketplacePayoutRailOptionPayoutMode

T = TypeVar("T", bound="MarketplacePayoutRailOption")


@_attrs_define
class MarketplacePayoutRailOption:
    """A rail as the seller choosing one sees it. The minimum and the fee note are served here because docs/82 §7 requires
    them **where the rail is chosen** — the rail changes what the seller actually receives.

        Attributes:
            code (str):
            name (str):
            minimum_minor (int): Below this a balance **rolls over** to the next run rather than being lost. Zero is
                meaningful and is account credit's real value.
            fee_note (str):
            proof_kinds (list[MarketplacePayoutProofKind]):
            payout_mode (MarketplacePayoutRailOptionPayoutMode): How the money actually leaves. `automated` — the weekly run
                sends it with no human. `manual` — an operator sends it from the payout queue, and the seller is told so **where
                they choose the rail**.

                ⛔ This exists because docs/82 §7 warned that a rail with no driver "would offer a vendor a choice that silently
                cannot pay". The owner ruled on 2026-08-28 that all rails go live staff-operated, so the honest answer had to be
                expressible before the rows existed. (Payoneer was withdrawn on 2026-10-25; each of PayPal, bank and crypto
                turns `automated` only after its staff test payout succeeds.) A payout on such a rail holds under
                `awaiting_manual_send` — a wait with a stated timescale, never a fault.
            eta_note (str): When the seller can expect the money, as prose. Prose rather than a number for the same reason
                `fee_note` is: "instantly" and "within 3 business days of the weekly run" are not the same kind of claim.
            requires_verification (bool): Whether this rail needs the seller's identity file approved before money may
                leave. ⚖️ Owner, 2026-08-28: *"show what is available after kyc"* — a screen cannot answer that from a hardcoded
                list, because the answer differs per rail and is operator-editable.

                ⛔ `false` for account credit **only**, and it is not a loophole: credit never leaves the platform, so there is
                no transfer for AML to be about. This field decides what the seller is SHOWN; the payout gate re-reads the
                underlying facts regardless (§7a).
    """

    code: str
    name: str
    minimum_minor: int
    fee_note: str
    proof_kinds: list[MarketplacePayoutProofKind]
    payout_mode: MarketplacePayoutRailOptionPayoutMode
    eta_note: str
    requires_verification: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        minimum_minor = self.minimum_minor

        fee_note = self.fee_note

        proof_kinds = []
        for proof_kinds_item_data in self.proof_kinds:
            proof_kinds_item = proof_kinds_item_data.value
            proof_kinds.append(proof_kinds_item)

        payout_mode = self.payout_mode.value

        eta_note = self.eta_note

        requires_verification = self.requires_verification

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "minimum_minor": minimum_minor,
                "fee_note": fee_note,
                "proof_kinds": proof_kinds,
                "payout_mode": payout_mode,
                "eta_note": eta_note,
                "requires_verification": requires_verification,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        minimum_minor = d.pop("minimum_minor")

        fee_note = d.pop("fee_note")

        proof_kinds = []
        _proof_kinds = d.pop("proof_kinds")
        for proof_kinds_item_data in _proof_kinds:
            proof_kinds_item = MarketplacePayoutProofKind(proof_kinds_item_data)

            proof_kinds.append(proof_kinds_item)

        payout_mode = MarketplacePayoutRailOptionPayoutMode(d.pop("payout_mode"))

        eta_note = d.pop("eta_note")

        requires_verification = d.pop("requires_verification")

        marketplace_payout_rail_option = cls(
            code=code,
            name=name,
            minimum_minor=minimum_minor,
            fee_note=fee_note,
            proof_kinds=proof_kinds,
            payout_mode=payout_mode,
            eta_note=eta_note,
            requires_verification=requires_verification,
        )

        marketplace_payout_rail_option.additional_properties = d
        return marketplace_payout_rail_option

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
