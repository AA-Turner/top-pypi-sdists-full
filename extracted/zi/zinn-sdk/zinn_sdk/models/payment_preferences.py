from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.card_reuse import CardReuse

if TYPE_CHECKING:
    from ..models.card_reuse_offer import CardReuseOffer


T = TypeVar("T", bound="PaymentPreferences")


@_attrs_define
class PaymentPreferences:
    """How an account intends to pay — the crypto election, the nominated primary/backup, and the two questions a billing
    screen must not answer for itself.

        Attributes:
            org_id (UUID):
            renewals_draw_credit (bool): Whether a renewal of this account may be paid from account credit before the stored
                card or PayPal: `true` when the customer opted in (`credit_first_for_renewals`), when there is no stored method
                to charge, and for a reseller's client. Example: True.
            credit_first_for_renewals (bool): "Use my Zinn® credit first for renewals", the customer's own opt-in. `true`: a
                renewal draws account credit (whole or part) before the stored card or PayPal. `false` (a new account's
                default): the stored method is charged and credit is left alone. Credit still settles a renewal when there is no
                stored method (rather than a lapse) and for a reseller's client. A crypto link renewal always settles from
                credit. Example: False.
            pays_by_crypto (bool): The account pays in crypto (NOWPayments). Satisfies the "at least one operational payment
                method" floor with no card on file, and moves the account to **invoice-ahead** renewal — crypto has no off-
                session primitive, so it can never be auto-charged. Example: False.
            primary_payment_method_id (None | UUID): The mandate charged first, or `null` if none is nominated or usable.
            backup_payment_method_id (None | UUID): The mandate charged if the primary declines.
            auto_renew_possible (bool): Whether this account can be charged unattended at all. `false` for a crypto-only
                account, and for one whose only mandates are rails Stripe will not let us reuse — both renew by invoice-ahead. ⛔
                The engine's answer, not the client's guess: a rule duplicated in TypeScript drifts from the one the rebill
                sweep applies. Example: True.
            fallback_reachable (bool): Whether the nominated backup could actually catch the primary's decline. `false` when
                there is no backup, or when it sits on a **different gateway** — a charge resolves one gateway per organisation,
                so a PayPal backup cannot rescue a Stripe primary. Surfaced so the customer is told when they nominate it, not
                on the night it fails. Example: True.
            card_reuse_default (CardReuse | None): The account's stored preference between paying once and saving the card,
                or `null` for no preference. Stored only: no card payment reads it yet, and a card added at a signed-in card
                step is still saved to the account.
            card_reuse_offer (CardReuseOffer): What the card step offers this account. The engine's answer, so the browser
                never restates the market rule.
            saved_methods_available (bool): Whether this account can store a card or PayPal method. `false` for an account
                billed through a reseller whose own gateway takes its payments, or whose reseller has turned off collection on
                the platform gateway: `POST /v1/payment-methods` answers `409`, the provider handles payment, and each order is
                paid individually. A reseller's client whose payments the platform collects stores cards as usual. Example:
                True.
            crypto_offered (bool): Whether "Add payment method" may offer paying by crypto: NOWPayments is switched on and
                the account's market row does not withhold crypto renewals (`crypto_auto_renew_offer`). Electing it
                (`pays_by_crypto: true`) moves renewals to invoice-ahead: before each period we e-mail an invoice with a crypto
                pay link. Example: True.
    """

    org_id: UUID
    renewals_draw_credit: bool
    credit_first_for_renewals: bool
    pays_by_crypto: bool
    primary_payment_method_id: None | UUID
    backup_payment_method_id: None | UUID
    auto_renew_possible: bool
    fallback_reachable: bool
    card_reuse_default: CardReuse | None
    card_reuse_offer: CardReuseOffer
    saved_methods_available: bool
    crypto_offered: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        renewals_draw_credit = self.renewals_draw_credit

        credit_first_for_renewals = self.credit_first_for_renewals

        pays_by_crypto = self.pays_by_crypto

        primary_payment_method_id: None | str
        if isinstance(self.primary_payment_method_id, UUID):
            primary_payment_method_id = str(self.primary_payment_method_id)
        else:
            primary_payment_method_id = self.primary_payment_method_id

        backup_payment_method_id: None | str
        if isinstance(self.backup_payment_method_id, UUID):
            backup_payment_method_id = str(self.backup_payment_method_id)
        else:
            backup_payment_method_id = self.backup_payment_method_id

        auto_renew_possible = self.auto_renew_possible

        fallback_reachable = self.fallback_reachable

        card_reuse_default: None | str
        if isinstance(self.card_reuse_default, CardReuse):
            card_reuse_default = self.card_reuse_default.value
        else:
            card_reuse_default = self.card_reuse_default

        card_reuse_offer = self.card_reuse_offer.to_dict()

        saved_methods_available = self.saved_methods_available

        crypto_offered = self.crypto_offered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "renewals_draw_credit": renewals_draw_credit,
                "credit_first_for_renewals": credit_first_for_renewals,
                "pays_by_crypto": pays_by_crypto,
                "primary_payment_method_id": primary_payment_method_id,
                "backup_payment_method_id": backup_payment_method_id,
                "auto_renew_possible": auto_renew_possible,
                "fallback_reachable": fallback_reachable,
                "card_reuse_default": card_reuse_default,
                "card_reuse_offer": card_reuse_offer,
                "saved_methods_available": saved_methods_available,
                "crypto_offered": crypto_offered,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.card_reuse_offer import CardReuseOffer  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        renewals_draw_credit = d.pop("renewals_draw_credit")

        credit_first_for_renewals = d.pop("credit_first_for_renewals")

        pays_by_crypto = d.pop("pays_by_crypto")

        def _parse_primary_payment_method_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                primary_payment_method_id_type_0 = UUID(data)

                return primary_payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        primary_payment_method_id = _parse_primary_payment_method_id(d.pop("primary_payment_method_id"))

        def _parse_backup_payment_method_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backup_payment_method_id_type_0 = UUID(data)

                return backup_payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        backup_payment_method_id = _parse_backup_payment_method_id(d.pop("backup_payment_method_id"))

        auto_renew_possible = d.pop("auto_renew_possible")

        fallback_reachable = d.pop("fallback_reachable")

        def _parse_card_reuse_default(data: object) -> CardReuse | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                card_reuse_default_type_1 = CardReuse(data)

                return card_reuse_default_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CardReuse | None, data)

        card_reuse_default = _parse_card_reuse_default(d.pop("card_reuse_default"))

        card_reuse_offer = CardReuseOffer.from_dict(d.pop("card_reuse_offer"))

        saved_methods_available = d.pop("saved_methods_available")

        crypto_offered = d.pop("crypto_offered")

        payment_preferences = cls(
            org_id=org_id,
            renewals_draw_credit=renewals_draw_credit,
            credit_first_for_renewals=credit_first_for_renewals,
            pays_by_crypto=pays_by_crypto,
            primary_payment_method_id=primary_payment_method_id,
            backup_payment_method_id=backup_payment_method_id,
            auto_renew_possible=auto_renew_possible,
            fallback_reachable=fallback_reachable,
            card_reuse_default=card_reuse_default,
            card_reuse_offer=card_reuse_offer,
            saved_methods_available=saved_methods_available,
            crypto_offered=crypto_offered,
        )

        payment_preferences.additional_properties = d
        return payment_preferences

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
