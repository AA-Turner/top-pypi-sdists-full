from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_method_state import MarketplacePayoutMethodState
from ..models.marketplace_payout_proof_kind import MarketplacePayoutProofKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPayoutMethod")


@_attrs_define
class AdminPayoutMethod:
    """
    Attributes:
        id (UUID):
        rail (str):
        rail_name (str):
        destination (str): ⛔ **Masked, always.** Enough to recognise which account this is, never enough to reproduce
            it. The whole value never leaves the engine on a read path.
        network (str): ⛔ Its own field, never folded into the address. Sending USDT TRC20 to a BEP20 address loses the
            money irrecoverably (docs/82 §7b), so the network is part of the destination's identity and the same address on
            two networks is two destinations.
        label (str):
        state (MarketplacePayoutMethodState): Where one destination is in its own verification (docs/82 §7c). `retired`
            rows are kept rather than deleted — a payout that went there is explained by them. `unsupported` is a
            destination on a method we no longer pay by (Payoneer; a bank account proved by a statement; a crypto wallet
            address) — kept, never paid to, and the seller is asked to choose PayPal, bank (Stripe) or crypto (NOWPayments)
            instead (owner, 2026-10-25).
        proof_kind (MarketplacePayoutProofKind): How ownership of the destination was shown. ⛔ Crypto is the honest
            exception and is recorded as one: docs/82 §7c states that *no document can prove wallet ownership*, so a signed
            message or a micro-transaction genuinely proves it, and a self-declared address is accepted as proportionate
            **given the change control** — with which one was used stored rather than assumed. `not_required` is account
            credit alone, which never leaves the platform. Since 2026-10-25 (owner: PayPal, bank via Stripe, crypto via
            NOWPayments only) new destinations use `email_link` (PayPal and crypto — the seller opens a link we sent to that
            address) or `provider_onboarding` (bank — Stripe's hosted onboarding); the older kinds remain only on historical
            rows.
        is_default (bool):
        permitted_proof_kinds (list[MarketplacePayoutProofKind]):
        rejection_reason (str | Unset):
        verified_at (datetime.datetime | None | Unset):
        hold_until (datetime.datetime | None | Unset): docs/82 §7c's 48-hour cooling-off on the **first** payout to this
            destination — long enough for the change notice to land, short enough that a seller who genuinely changed bank
            barely notices. `null` once the hold has been spent by a payout, or for account credit, which never leaves the
            platform.
        country (str | Unset): The bank account's country (bank destinations set up through Stripe).
        awaiting_email_link (bool | Unset): True when the seller's next step is opening the link we e-mailed.
        vendor_id (UUID | Unset):
        org_id (UUID | Unset):
        vendor_display_name (str | Unset):
        proof_reference (str | Unset):
        proof_document_id (None | Unset | UUID):
        verified_by (str | Unset):
        first_paid_at (datetime.datetime | None | Unset): When money first went here. Once set the cooling-off is spent
            — §7c holds the **first** payout to a destination, not every one.
        change_notified_at (datetime.datetime | None | Unset): When §7c rule 2's notice went to the seller's **old**
            contact details. Null on a changed destination is a control that did not happen.
    """

    id: UUID
    rail: str
    rail_name: str
    destination: str
    network: str
    label: str
    state: MarketplacePayoutMethodState
    proof_kind: MarketplacePayoutProofKind
    is_default: bool
    permitted_proof_kinds: list[MarketplacePayoutProofKind]
    rejection_reason: str | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    hold_until: datetime.datetime | None | Unset = UNSET
    country: str | Unset = UNSET
    awaiting_email_link: bool | Unset = UNSET
    vendor_id: UUID | Unset = UNSET
    org_id: UUID | Unset = UNSET
    vendor_display_name: str | Unset = UNSET
    proof_reference: str | Unset = UNSET
    proof_document_id: None | Unset | UUID = UNSET
    verified_by: str | Unset = UNSET
    first_paid_at: datetime.datetime | None | Unset = UNSET
    change_notified_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        rail = self.rail

        rail_name = self.rail_name

        destination = self.destination

        network = self.network

        label = self.label

        state = self.state.value

        proof_kind = self.proof_kind.value

        is_default = self.is_default

        permitted_proof_kinds = []
        for permitted_proof_kinds_item_data in self.permitted_proof_kinds:
            permitted_proof_kinds_item = permitted_proof_kinds_item_data.value
            permitted_proof_kinds.append(permitted_proof_kinds_item)

        rejection_reason = self.rejection_reason

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        hold_until: None | str | Unset
        if isinstance(self.hold_until, Unset):
            hold_until = UNSET
        elif isinstance(self.hold_until, datetime.datetime):
            hold_until = self.hold_until.isoformat()
        else:
            hold_until = self.hold_until

        country = self.country

        awaiting_email_link = self.awaiting_email_link

        vendor_id: str | Unset = UNSET
        if not isinstance(self.vendor_id, Unset):
            vendor_id = str(self.vendor_id)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        vendor_display_name = self.vendor_display_name

        proof_reference = self.proof_reference

        proof_document_id: None | str | Unset
        if isinstance(self.proof_document_id, Unset):
            proof_document_id = UNSET
        elif isinstance(self.proof_document_id, UUID):
            proof_document_id = str(self.proof_document_id)
        else:
            proof_document_id = self.proof_document_id

        verified_by = self.verified_by

        first_paid_at: None | str | Unset
        if isinstance(self.first_paid_at, Unset):
            first_paid_at = UNSET
        elif isinstance(self.first_paid_at, datetime.datetime):
            first_paid_at = self.first_paid_at.isoformat()
        else:
            first_paid_at = self.first_paid_at

        change_notified_at: None | str | Unset
        if isinstance(self.change_notified_at, Unset):
            change_notified_at = UNSET
        elif isinstance(self.change_notified_at, datetime.datetime):
            change_notified_at = self.change_notified_at.isoformat()
        else:
            change_notified_at = self.change_notified_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "rail": rail,
                "rail_name": rail_name,
                "destination": destination,
                "network": network,
                "label": label,
                "state": state,
                "proof_kind": proof_kind,
                "is_default": is_default,
                "permitted_proof_kinds": permitted_proof_kinds,
            }
        )
        if rejection_reason is not UNSET:
            field_dict["rejection_reason"] = rejection_reason
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if hold_until is not UNSET:
            field_dict["hold_until"] = hold_until
        if country is not UNSET:
            field_dict["country"] = country
        if awaiting_email_link is not UNSET:
            field_dict["awaiting_email_link"] = awaiting_email_link
        if vendor_id is not UNSET:
            field_dict["vendor_id"] = vendor_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if vendor_display_name is not UNSET:
            field_dict["vendor_display_name"] = vendor_display_name
        if proof_reference is not UNSET:
            field_dict["proof_reference"] = proof_reference
        if proof_document_id is not UNSET:
            field_dict["proof_document_id"] = proof_document_id
        if verified_by is not UNSET:
            field_dict["verified_by"] = verified_by
        if first_paid_at is not UNSET:
            field_dict["first_paid_at"] = first_paid_at
        if change_notified_at is not UNSET:
            field_dict["change_notified_at"] = change_notified_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        rail = d.pop("rail")

        rail_name = d.pop("rail_name")

        destination = d.pop("destination")

        network = d.pop("network")

        label = d.pop("label")

        state = MarketplacePayoutMethodState(d.pop("state"))

        proof_kind = MarketplacePayoutProofKind(d.pop("proof_kind"))

        is_default = d.pop("is_default")

        permitted_proof_kinds = []
        _permitted_proof_kinds = d.pop("permitted_proof_kinds")
        for permitted_proof_kinds_item_data in _permitted_proof_kinds:
            permitted_proof_kinds_item = MarketplacePayoutProofKind(permitted_proof_kinds_item_data)

            permitted_proof_kinds.append(permitted_proof_kinds_item)

        rejection_reason = d.pop("rejection_reason", UNSET)

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        def _parse_hold_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                hold_until_type_0 = datetime.datetime.fromisoformat(data)

                return hold_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        hold_until = _parse_hold_until(d.pop("hold_until", UNSET))

        country = d.pop("country", UNSET)

        awaiting_email_link = d.pop("awaiting_email_link", UNSET)

        _vendor_id = d.pop("vendor_id", UNSET)
        vendor_id: UUID | Unset
        if isinstance(_vendor_id, Unset):
            vendor_id = UNSET
        else:
            vendor_id = UUID(_vendor_id)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        vendor_display_name = d.pop("vendor_display_name", UNSET)

        proof_reference = d.pop("proof_reference", UNSET)

        def _parse_proof_document_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proof_document_id_type_0 = UUID(data)

                return proof_document_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        proof_document_id = _parse_proof_document_id(d.pop("proof_document_id", UNSET))

        verified_by = d.pop("verified_by", UNSET)

        def _parse_first_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_paid_at = _parse_first_paid_at(d.pop("first_paid_at", UNSET))

        def _parse_change_notified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return change_notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        change_notified_at = _parse_change_notified_at(d.pop("change_notified_at", UNSET))

        admin_payout_method = cls(
            id=id,
            rail=rail,
            rail_name=rail_name,
            destination=destination,
            network=network,
            label=label,
            state=state,
            proof_kind=proof_kind,
            is_default=is_default,
            permitted_proof_kinds=permitted_proof_kinds,
            rejection_reason=rejection_reason,
            verified_at=verified_at,
            hold_until=hold_until,
            country=country,
            awaiting_email_link=awaiting_email_link,
            vendor_id=vendor_id,
            org_id=org_id,
            vendor_display_name=vendor_display_name,
            proof_reference=proof_reference,
            proof_document_id=proof_document_id,
            verified_by=verified_by,
            first_paid_at=first_paid_at,
            change_notified_at=change_notified_at,
        )

        admin_payout_method.additional_properties = d
        return admin_payout_method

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
