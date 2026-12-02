from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_hold_reason import MarketplacePayoutHoldReason
from ..models.marketplace_payout_state import MarketplacePayoutState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayout")


@_attrs_define
class MarketplacePayout:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (MarketplacePayoutState): ⛔ `held` is not a failure and must not be retried blindly — it is the AML gate
            (docs/82 §7a: the payout is held, never the sale), a ceiling, or a missing verified destination. Each carries a
            `hold_reason`, and each is cleared by a human doing something rather than by the next run trying again harder.
        amount_minor (int): The FULL amount owed. ⛔ A payout over a ceiling is HELD at its full value, never silently
            paid smaller — a truncating ceiling leaves the seller short, the ledger saying paid, and nothing raising
            (docs/82 §10c #8).
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        created_at (datetime.datetime):
        rail (None | str | Unset):
        rail_name (None | str | Unset):
        hold_reason (MarketplacePayoutHoldReason | None | Unset):
        external_ref (str | Unset): The rail's own reference — a transaction hash, a batch id. Empty for account credit,
            which never leaves the platform and therefore has no external record.
        note (str | Unset):
        fee_minor (int | Unset): The payment provider's fee, passed on AT COST and taken off this payout (owner ruling
            2026-10-25 — PayPal 2% capped USD 14 domestic / USD 90 international; bank and crypto e-mail payouts carry
            none). 0 when there is no fee.
        net_minor (int | Unset): What reaches the seller — `amount_minor - fee_minor`.
        statement_number (None | str | Unset): The self-billed invoice number (`ZD-SBI-YYYY-NNNNNN`) — the payout
            statement IS the seller's invoice to us (docs/78 §11.4, §13.2). Set once the payout is paid; then `GET
            …/payouts/{payout_id}/statement` returns the document.
        sent_at (datetime.datetime | None | Unset): When the provider ACCEPTED the transfer. A `sent` payout has left
            our balance and is still moving (PayPal, crypto e-mail payout); it becomes `paid` when the provider confirms, or
            `failed` (and the balance comes back) if it is refused or returned.
        settled_at (datetime.datetime | None | Unset):
    """

    id: UUID
    state: MarketplacePayoutState
    amount_minor: int
    currency: str
    created_at: datetime.datetime
    rail: None | str | Unset = UNSET
    rail_name: None | str | Unset = UNSET
    hold_reason: MarketplacePayoutHoldReason | None | Unset = UNSET
    external_ref: str | Unset = UNSET
    note: str | Unset = UNSET
    fee_minor: int | Unset = UNSET
    net_minor: int | Unset = UNSET
    statement_number: None | str | Unset = UNSET
    sent_at: datetime.datetime | None | Unset = UNSET
    settled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        amount_minor = self.amount_minor

        currency = self.currency

        created_at = self.created_at.isoformat()

        rail: None | str | Unset
        if isinstance(self.rail, Unset):
            rail = UNSET
        else:
            rail = self.rail

        rail_name: None | str | Unset
        if isinstance(self.rail_name, Unset):
            rail_name = UNSET
        else:
            rail_name = self.rail_name

        hold_reason: None | str | Unset
        if isinstance(self.hold_reason, Unset):
            hold_reason = UNSET
        elif isinstance(self.hold_reason, MarketplacePayoutHoldReason):
            hold_reason = self.hold_reason.value
        else:
            hold_reason = self.hold_reason

        external_ref = self.external_ref

        note = self.note

        fee_minor = self.fee_minor

        net_minor = self.net_minor

        statement_number: None | str | Unset
        if isinstance(self.statement_number, Unset):
            statement_number = UNSET
        else:
            statement_number = self.statement_number

        sent_at: None | str | Unset
        if isinstance(self.sent_at, Unset):
            sent_at = UNSET
        elif isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        settled_at: None | str | Unset
        if isinstance(self.settled_at, Unset):
            settled_at = UNSET
        elif isinstance(self.settled_at, datetime.datetime):
            settled_at = self.settled_at.isoformat()
        else:
            settled_at = self.settled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
                "amount_minor": amount_minor,
                "currency": currency,
                "created_at": created_at,
            }
        )
        if rail is not UNSET:
            field_dict["rail"] = rail
        if rail_name is not UNSET:
            field_dict["rail_name"] = rail_name
        if hold_reason is not UNSET:
            field_dict["hold_reason"] = hold_reason
        if external_ref is not UNSET:
            field_dict["external_ref"] = external_ref
        if note is not UNSET:
            field_dict["note"] = note
        if fee_minor is not UNSET:
            field_dict["fee_minor"] = fee_minor
        if net_minor is not UNSET:
            field_dict["net_minor"] = net_minor
        if statement_number is not UNSET:
            field_dict["statement_number"] = statement_number
        if sent_at is not UNSET:
            field_dict["sent_at"] = sent_at
        if settled_at is not UNSET:
            field_dict["settled_at"] = settled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = MarketplacePayoutState(d.pop("state"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_rail(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        rail = _parse_rail(d.pop("rail", UNSET))

        def _parse_rail_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        rail_name = _parse_rail_name(d.pop("rail_name", UNSET))

        def _parse_hold_reason(data: object) -> MarketplacePayoutHoldReason | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                hold_reason_type_0 = MarketplacePayoutHoldReason(data)

                return hold_reason_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePayoutHoldReason | None | Unset, data)

        hold_reason = _parse_hold_reason(d.pop("hold_reason", UNSET))

        external_ref = d.pop("external_ref", UNSET)

        note = d.pop("note", UNSET)

        fee_minor = d.pop("fee_minor", UNSET)

        net_minor = d.pop("net_minor", UNSET)

        def _parse_statement_number(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        statement_number = _parse_statement_number(d.pop("statement_number", UNSET))

        def _parse_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sent_at = _parse_sent_at(d.pop("sent_at", UNSET))

        def _parse_settled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settled_at_type_0 = datetime.datetime.fromisoformat(data)

                return settled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        settled_at = _parse_settled_at(d.pop("settled_at", UNSET))

        marketplace_payout = cls(
            id=id,
            state=state,
            amount_minor=amount_minor,
            currency=currency,
            created_at=created_at,
            rail=rail,
            rail_name=rail_name,
            hold_reason=hold_reason,
            external_ref=external_ref,
            note=note,
            fee_minor=fee_minor,
            net_minor=net_minor,
            statement_number=statement_number,
            sent_at=sent_at,
            settled_at=settled_at,
        )

        marketplace_payout.additional_properties = d
        return marketplace_payout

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
