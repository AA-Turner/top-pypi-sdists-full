from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_wallet_top_up_decline_class_type_1 import ClientWalletTopUpDeclineClassType1
from ..models.client_wallet_top_up_purpose import ClientWalletTopUpPurpose
from ..models.client_wallet_top_up_status import ClientWalletTopUpStatus
from ..models.payment_decline_class import PaymentDeclineClass
from ..types import UNSET, Unset

T = TypeVar("T", bound="ClientWalletTopUp")


@_attrs_define
class ClientWalletTopUp:
    """One attempt to add credit. Charged on the provider's own gateway for a reseller's client, and on Zinn®'s when bought
    directly.

    ⭐ **Four money figures, not one, and the reason is the crypto rail.** `quoted_minor` is what was asked for;
    `settled_minor` is what actually arrived; `fee_minor` is what the provider kept out of that settlement;
    `credited_minor` is what went into the balance. On a card they agree. On crypto they do not, because the value of
    the coin moves between quote and confirmation — and Zinn® credits **what settled**, so the customer is owed a
    visible explanation of the gap rather than a balance that silently disagrees with their receipt.

    ⛔ `settled_minor` and `fee_minor` are **nullable, and null means *not known yet*** — never zero. A pending crypto
    invoice has not settled, and a gateway that did not report a fee has not told us there was none.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            amount_minor (int):
            currency (str):
            status (ClientWalletTopUpStatus): ⛔ Credit is written on `captured` only. `pending` (a crypto invoice
                confirming) and `requires_action` (3-D Secure, or a PayPal approval) both mean the money has not arrived yet.
            refunded_minor (int):
            refundable_minor (int): What is left to send back to the card. Zero unless it captured.
            created_at (datetime.datetime):
            decline_class (ClientWalletTopUpDeclineClassType1 | PaymentDeclineClass | Unset): Zinn® credit only
                (`/v1/wallet/top-ups`): the class of a REFUSED top-up (PAYNOTICE, row 1108#29), so the screen says what happened
                and what to do. Empty when it did not fail, failed for a reason that is no decline, or predates the class.
            quoted_minor (int | Unset): What the customer asked to add, and what the screen promised them.
            settled_minor (int | None | Unset): What actually arrived. **`null` = not known yet**, never zero.
            fee_minor (int | None | Unset): What the provider kept out of the settlement. **`null` = not known**, never zero
                — recording an unknown as `0` would credit the customer the shortfall.
            credited_minor (int | Unset): What went into the balance — `settled_minor - fee_minor`.
            shortfall_minor (int | None | Unset): `quoted_minor - credited_minor`. `null` until the top-up settles. Derived
                rather than stored: it is a difference between two recorded facts, and a stored copy is a second source of truth
                that drifts.
            purpose (ClientWalletTopUpPurpose | Unset):
            is_auto (bool | Unset): Whether a standing instruction created this, rather than a person.
            ai_pack (None | str | Unset): ONE wallet (owner ruling 2026-12-06): the AI credit pack this top-up buys (the
                `ai_pack` code sent on `POST /v1/wallet/top-ups`), or `null` for a plain top-up.
            replayed (bool | Unset): True when this answer is an EARLIER attempt on the same `idempotency_key`: this request
                charged nothing. A client must not report it as a new payment. Absent or false on a new attempt and in the
                history list.
            action_url (str | Unset): Where the customer must go to finish paying — a crypto pay-link or an SCA challenge.
                Losing it strands a pending top-up with no way to complete it.
            client_secret (str | Unset): 3DSFIX-B (DAY-0755). Zinn® card top-ups only, and only on the response that started
                a Stripe charge the bank wants to check (`requires_action`). The dashboard hands it, with `publishable_key`, to
                Stripe.js so the 3-D Secure check opens IN THE PAGE, never a popup. Never stored and never in a list. Absent on
                a reseller client's top-up (that Stripe account's key is not served). Never on an automatic top-up (WALLET3DS):
                nobody is present to answer the bank, so it fails with the `authentication` decline class and the customer is
                mailed a link to top up instead.
            publishable_key (str | Unset): The Zinn® Stripe publishable key (`pk_…`, public by design) that loads Stripe.js
                for `client_secret`. Present exactly when `client_secret` is.
            gateway (str | Unset): The provider's driver — `stripe`, `paypal`, `nowpayments`. ⛔ Never a credential and never
                a merchant-account reference: which account your provider banks with is their commercial information.
            error (str | Unset): The gateway's refusal, in words the customer can act on.
            captured_at (datetime.datetime | None | Unset):
    """

    id: UUID
    amount_minor: int
    currency: str
    status: ClientWalletTopUpStatus
    refunded_minor: int
    refundable_minor: int
    created_at: datetime.datetime
    decline_class: ClientWalletTopUpDeclineClassType1 | PaymentDeclineClass | Unset = UNSET
    quoted_minor: int | Unset = UNSET
    settled_minor: int | None | Unset = UNSET
    fee_minor: int | None | Unset = UNSET
    credited_minor: int | Unset = UNSET
    shortfall_minor: int | None | Unset = UNSET
    purpose: ClientWalletTopUpPurpose | Unset = UNSET
    is_auto: bool | Unset = UNSET
    ai_pack: None | str | Unset = UNSET
    replayed: bool | Unset = UNSET
    action_url: str | Unset = UNSET
    client_secret: str | Unset = UNSET
    publishable_key: str | Unset = UNSET
    gateway: str | Unset = UNSET
    error: str | Unset = UNSET
    captured_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        amount_minor = self.amount_minor

        currency = self.currency

        status = self.status.value

        refunded_minor = self.refunded_minor

        refundable_minor = self.refundable_minor

        created_at = self.created_at.isoformat()

        decline_class: str | Unset
        if isinstance(self.decline_class, Unset):
            decline_class = UNSET
        elif isinstance(self.decline_class, PaymentDeclineClass):
            decline_class = self.decline_class.value
        else:
            decline_class = self.decline_class.value

        quoted_minor = self.quoted_minor

        settled_minor: int | None | Unset
        if isinstance(self.settled_minor, Unset):
            settled_minor = UNSET
        else:
            settled_minor = self.settled_minor

        fee_minor: int | None | Unset
        if isinstance(self.fee_minor, Unset):
            fee_minor = UNSET
        else:
            fee_minor = self.fee_minor

        credited_minor = self.credited_minor

        shortfall_minor: int | None | Unset
        if isinstance(self.shortfall_minor, Unset):
            shortfall_minor = UNSET
        else:
            shortfall_minor = self.shortfall_minor

        purpose: str | Unset = UNSET
        if not isinstance(self.purpose, Unset):
            purpose = self.purpose.value

        is_auto = self.is_auto

        ai_pack: None | str | Unset
        if isinstance(self.ai_pack, Unset):
            ai_pack = UNSET
        else:
            ai_pack = self.ai_pack

        replayed = self.replayed

        action_url = self.action_url

        client_secret = self.client_secret

        publishable_key = self.publishable_key

        gateway = self.gateway

        error = self.error

        captured_at: None | str | Unset
        if isinstance(self.captured_at, Unset):
            captured_at = UNSET
        elif isinstance(self.captured_at, datetime.datetime):
            captured_at = self.captured_at.isoformat()
        else:
            captured_at = self.captured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "amount_minor": amount_minor,
                "currency": currency,
                "status": status,
                "refunded_minor": refunded_minor,
                "refundable_minor": refundable_minor,
                "created_at": created_at,
            }
        )
        if decline_class is not UNSET:
            field_dict["decline_class"] = decline_class
        if quoted_minor is not UNSET:
            field_dict["quoted_minor"] = quoted_minor
        if settled_minor is not UNSET:
            field_dict["settled_minor"] = settled_minor
        if fee_minor is not UNSET:
            field_dict["fee_minor"] = fee_minor
        if credited_minor is not UNSET:
            field_dict["credited_minor"] = credited_minor
        if shortfall_minor is not UNSET:
            field_dict["shortfall_minor"] = shortfall_minor
        if purpose is not UNSET:
            field_dict["purpose"] = purpose
        if is_auto is not UNSET:
            field_dict["is_auto"] = is_auto
        if ai_pack is not UNSET:
            field_dict["ai_pack"] = ai_pack
        if replayed is not UNSET:
            field_dict["replayed"] = replayed
        if action_url is not UNSET:
            field_dict["action_url"] = action_url
        if client_secret is not UNSET:
            field_dict["client_secret"] = client_secret
        if publishable_key is not UNSET:
            field_dict["publishable_key"] = publishable_key
        if gateway is not UNSET:
            field_dict["gateway"] = gateway
        if error is not UNSET:
            field_dict["error"] = error
        if captured_at is not UNSET:
            field_dict["captured_at"] = captured_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        status = ClientWalletTopUpStatus(d.pop("status"))

        refunded_minor = d.pop("refunded_minor")

        refundable_minor = d.pop("refundable_minor")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_decline_class(data: object) -> ClientWalletTopUpDeclineClassType1 | PaymentDeclineClass | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decline_class_type_0 = PaymentDeclineClass(data)

                return decline_class_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, str):
                raise TypeError()
            decline_class_type_1 = ClientWalletTopUpDeclineClassType1(data)

            return decline_class_type_1

        decline_class = _parse_decline_class(d.pop("decline_class", UNSET))

        quoted_minor = d.pop("quoted_minor", UNSET)

        def _parse_settled_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        settled_minor = _parse_settled_minor(d.pop("settled_minor", UNSET))

        def _parse_fee_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        fee_minor = _parse_fee_minor(d.pop("fee_minor", UNSET))

        credited_minor = d.pop("credited_minor", UNSET)

        def _parse_shortfall_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        shortfall_minor = _parse_shortfall_minor(d.pop("shortfall_minor", UNSET))

        _purpose = d.pop("purpose", UNSET)
        purpose: ClientWalletTopUpPurpose | Unset
        if isinstance(_purpose, Unset):
            purpose = UNSET
        else:
            purpose = ClientWalletTopUpPurpose(_purpose)

        is_auto = d.pop("is_auto", UNSET)

        def _parse_ai_pack(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        ai_pack = _parse_ai_pack(d.pop("ai_pack", UNSET))

        replayed = d.pop("replayed", UNSET)

        action_url = d.pop("action_url", UNSET)

        client_secret = d.pop("client_secret", UNSET)

        publishable_key = d.pop("publishable_key", UNSET)

        gateway = d.pop("gateway", UNSET)

        error = d.pop("error", UNSET)

        def _parse_captured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                captured_at_type_0 = datetime.datetime.fromisoformat(data)

                return captured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        captured_at = _parse_captured_at(d.pop("captured_at", UNSET))

        client_wallet_top_up = cls(
            id=id,
            amount_minor=amount_minor,
            currency=currency,
            status=status,
            refunded_minor=refunded_minor,
            refundable_minor=refundable_minor,
            created_at=created_at,
            decline_class=decline_class,
            quoted_minor=quoted_minor,
            settled_minor=settled_minor,
            fee_minor=fee_minor,
            credited_minor=credited_minor,
            shortfall_minor=shortfall_minor,
            purpose=purpose,
            is_auto=is_auto,
            ai_pack=ai_pack,
            replayed=replayed,
            action_url=action_url,
            client_secret=client_secret,
            publishable_key=publishable_key,
            gateway=gateway,
            error=error,
            captured_at=captured_at,
        )

        client_wallet_top_up.additional_properties = d
        return client_wallet_top_up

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
