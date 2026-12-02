from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.card_reuse import CardReuse
from ..models.card_reuse_offer_basis import CardReuseOfferBasis
from ..models.card_reuse_offer_other_auto_renew_item import CardReuseOfferOtherAutoRenewItem
from ..models.card_reuse_offer_reason import CardReuseOfferReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="CardReuseOffer")


@_attrs_define
class CardReuseOffer:
    """What the card step offers this account. The engine's answer, so the browser never restates the market rule.

    Attributes:
        shown (bool): Whether this account's market allows an unattended card charge, so "Renew automatically" is
            offered for a card. `false` in a market where it cannot be made (the `BillingMarketRule` table): the card pays
            once, and PayPal or crypto may still renew automatically.
        default (CardReuse): A preference between paying once (`once`) and saving the card for automatic renewal
            (`save_for_renewals`), stored as the account's preference (`card_reuse_default`). An order card payment
            (`startOrderCardPayment`) resolves the request's `save_card` through the same rule: the card is kept only when
            the request asks for it and the account's market lets a card renew unattended; otherwise the payment is one-
            time. Example: once.
        country (str): The ISO 3166-1 alpha-2 country the offer was decided on, or empty. Example: ID.
        basis (CardReuseOfferBasis): Where `country` came from: the card's issuing country, the billing country, or
            neither is known (ungoverned, default-allow).
        reason (CardReuseOfferReason | Unset): Why a card cannot renew when `shown` is false: `market` (this country's
            rule) or `reseller` (the account buys under an active reseller, so no mandate is kept). Empty when `shown` is
            true. Display only: it decides nothing about the payment.
        other_auto_renew (list[CardReuseOfferOtherAutoRenewItem] | Unset): The non-card methods that can renew
            automatically on this platform right now (PayPal when its gateway is enabled; crypto when crypto auto-renew is
            switched on and NOWPayments is configured). The card step names them in its one-line warning when a card cannot
            renew (`shown: false`) or the bank refused the recurring mandate.
    """

    shown: bool
    default: CardReuse
    country: str
    basis: CardReuseOfferBasis
    reason: CardReuseOfferReason | Unset = UNSET
    other_auto_renew: list[CardReuseOfferOtherAutoRenewItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shown = self.shown

        default = self.default.value

        country = self.country

        basis = self.basis.value

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        other_auto_renew: list[str] | Unset = UNSET
        if not isinstance(self.other_auto_renew, Unset):
            other_auto_renew = []
            for other_auto_renew_item_data in self.other_auto_renew:
                other_auto_renew_item = other_auto_renew_item_data.value
                other_auto_renew.append(other_auto_renew_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "shown": shown,
                "default": default,
                "country": country,
                "basis": basis,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if other_auto_renew is not UNSET:
            field_dict["other_auto_renew"] = other_auto_renew

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shown = d.pop("shown")

        default = CardReuse(d.pop("default"))

        country = d.pop("country")

        basis = CardReuseOfferBasis(d.pop("basis"))

        _reason = d.pop("reason", UNSET)
        reason: CardReuseOfferReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = CardReuseOfferReason(_reason)

        _other_auto_renew = d.pop("other_auto_renew", UNSET)
        other_auto_renew: list[CardReuseOfferOtherAutoRenewItem] | Unset = UNSET
        if _other_auto_renew is not UNSET:
            other_auto_renew = []
            for other_auto_renew_item_data in _other_auto_renew:
                other_auto_renew_item = CardReuseOfferOtherAutoRenewItem(other_auto_renew_item_data)

                other_auto_renew.append(other_auto_renew_item)

        card_reuse_offer = cls(
            shown=shown,
            default=default,
            country=country,
            basis=basis,
            reason=reason,
            other_auto_renew=other_auto_renew,
        )

        card_reuse_offer.additional_properties = d
        return card_reuse_offer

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
