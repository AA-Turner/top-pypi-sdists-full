from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_market_rule_auto_renew_offer import BillingMarketRuleAutoRenewOffer
from ..models.billing_market_rule_crypto_auto_renew_offer import BillingMarketRuleCryptoAutoRenewOffer
from ..models.billing_market_rule_paypal_auto_renew_offer import BillingMarketRulePaypalAutoRenewOffer
from ..models.billing_market_rule_policy import BillingMarketRulePolicy

T = TypeVar("T", bound="BillingMarketRule")


@_attrs_define
class BillingMarketRule:
    """One market's rebilling policy — the operator-editable manual-renewal table (W26-K, owner ruling 2026-08-24). Every
    row is a claim about payment regulation frozen at the moment it was written, so it carries the reason and the source
    that let a later reader re-check it.

        Attributes:
            country (str):
            policy (BillingMarketRulePolicy): `requires_mandate_registration` is a real third state, not a synonym for
                `manual_only`: India's RBI framework does not forbid recurring card charges, it requires a registered mandate
                with pre-debit notification that we do not operate. It behaves as manual today and says exactly why.
            reason (str):
            reason_key (None | str): Set only while `reason` is still the wording the platform seeded (for example
                `in_rbi_emandate`), so a client renders it in the reader's language from its own catalogue. `null` once an
                operator has rewritten the reason: their words are shown as typed.
            source_url (str):
            notify_customer (bool):
            notice_days_before_due (int):
            auto_renew_offer (BillingMarketRuleAutoRenewOffer): Whether the card step offers "save this card and renew
                automatically" in this market. A market on a manual-renewal policy is never offered it, whatever this says. A
                country with no row is offered it.
            paypal_auto_renew_offer (BillingMarketRulePaypalAutoRenewOffer): Whether PayPal may be offered as a renewing
                method to customers in this market. A country with no row is offered it.
            crypto_auto_renew_offer (BillingMarketRuleCryptoAutoRenewOffer): Whether crypto renewals (a pay link each
                period) may be offered to customers in this market. A country with no row is offered it.
            offer_source (str): Where a `not_offered` decision comes from (a URL or a note).
            recheck_on (datetime.date | None): The date the source must be read again. Null only while the offer is on.
            updated_by (str):
            updated_at (datetime.datetime):
            orgs_affected (int): How many organisations this rule currently governs — sent WITH the rule, because an
                operator about to restrict a market needs to know how many paying customers they are moving onto manual renewal
                BEFORE they press save.
    """

    country: str
    policy: BillingMarketRulePolicy
    reason: str
    reason_key: None | str
    source_url: str
    notify_customer: bool
    notice_days_before_due: int
    auto_renew_offer: BillingMarketRuleAutoRenewOffer
    paypal_auto_renew_offer: BillingMarketRulePaypalAutoRenewOffer
    crypto_auto_renew_offer: BillingMarketRuleCryptoAutoRenewOffer
    offer_source: str
    recheck_on: datetime.date | None
    updated_by: str
    updated_at: datetime.datetime
    orgs_affected: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        policy = self.policy.value

        reason = self.reason

        reason_key: None | str
        reason_key = self.reason_key

        source_url = self.source_url

        notify_customer = self.notify_customer

        notice_days_before_due = self.notice_days_before_due

        auto_renew_offer = self.auto_renew_offer.value

        paypal_auto_renew_offer = self.paypal_auto_renew_offer.value

        crypto_auto_renew_offer = self.crypto_auto_renew_offer.value

        offer_source = self.offer_source

        recheck_on: None | str
        if isinstance(self.recheck_on, datetime.date):
            recheck_on = self.recheck_on.isoformat()
        else:
            recheck_on = self.recheck_on

        updated_by = self.updated_by

        updated_at = self.updated_at.isoformat()

        orgs_affected = self.orgs_affected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "policy": policy,
                "reason": reason,
                "reason_key": reason_key,
                "source_url": source_url,
                "notify_customer": notify_customer,
                "notice_days_before_due": notice_days_before_due,
                "auto_renew_offer": auto_renew_offer,
                "paypal_auto_renew_offer": paypal_auto_renew_offer,
                "crypto_auto_renew_offer": crypto_auto_renew_offer,
                "offer_source": offer_source,
                "recheck_on": recheck_on,
                "updated_by": updated_by,
                "updated_at": updated_at,
                "orgs_affected": orgs_affected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        policy = BillingMarketRulePolicy(d.pop("policy"))

        reason = d.pop("reason")

        def _parse_reason_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        reason_key = _parse_reason_key(d.pop("reason_key"))

        source_url = d.pop("source_url")

        notify_customer = d.pop("notify_customer")

        notice_days_before_due = d.pop("notice_days_before_due")

        auto_renew_offer = BillingMarketRuleAutoRenewOffer(d.pop("auto_renew_offer"))

        paypal_auto_renew_offer = BillingMarketRulePaypalAutoRenewOffer(d.pop("paypal_auto_renew_offer"))

        crypto_auto_renew_offer = BillingMarketRuleCryptoAutoRenewOffer(d.pop("crypto_auto_renew_offer"))

        offer_source = d.pop("offer_source")

        def _parse_recheck_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recheck_on_type_0 = datetime.date.fromisoformat(data)

                return recheck_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        recheck_on = _parse_recheck_on(d.pop("recheck_on"))

        updated_by = d.pop("updated_by")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        orgs_affected = d.pop("orgs_affected")

        billing_market_rule = cls(
            country=country,
            policy=policy,
            reason=reason,
            reason_key=reason_key,
            source_url=source_url,
            notify_customer=notify_customer,
            notice_days_before_due=notice_days_before_due,
            auto_renew_offer=auto_renew_offer,
            paypal_auto_renew_offer=paypal_auto_renew_offer,
            crypto_auto_renew_offer=crypto_auto_renew_offer,
            offer_source=offer_source,
            recheck_on=recheck_on,
            updated_by=updated_by,
            updated_at=updated_at,
            orgs_affected=orgs_affected,
        )

        billing_market_rule.additional_properties = d
        return billing_market_rule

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
