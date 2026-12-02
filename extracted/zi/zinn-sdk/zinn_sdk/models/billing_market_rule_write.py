from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_market_rule_write_auto_renew_offer import BillingMarketRuleWriteAutoRenewOffer
from ..models.billing_market_rule_write_crypto_auto_renew_offer import BillingMarketRuleWriteCryptoAutoRenewOffer
from ..models.billing_market_rule_write_paypal_auto_renew_offer import BillingMarketRuleWritePaypalAutoRenewOffer
from ..models.billing_market_rule_write_policy import BillingMarketRuleWritePolicy
from ..types import UNSET, Unset

T = TypeVar("T", bound="BillingMarketRuleWrite")


@_attrs_define
class BillingMarketRuleWrite:
    """
    Attributes:
        country (str):
        policy (BillingMarketRuleWritePolicy):
        reason (str): Required and never blank. A market restriction with no stated reason is correct on the day it is
            written, unfalsifiable a year later, and nobody dares remove it.
        source_url (str | Unset):
        notify_customer (bool | Unset):  Default: True.
        notice_days_before_due (int | Unset):  Default: 14.
        auto_renew_offer (BillingMarketRuleWriteAutoRenewOffer | Unset): Optional. Omit all three offer fields to leave
            the stored offer of an existing market unchanged. When the write creates a NEW market on a manual-renewal policy
            and omits them, the row is stored `not_offered` with the rule's `source_url` as its source and a re-check date
            six months out. `not_offered` requires `offer_source` and a future `recheck_on`.
        paypal_auto_renew_offer (BillingMarketRuleWritePaypalAutoRenewOffer | Unset): Optional; omitted keeps the stored
            value. `not_offered` requires `offer_source`.
        crypto_auto_renew_offer (BillingMarketRuleWriteCryptoAutoRenewOffer | Unset): Optional; omitted keeps the stored
            value. `not_offered` requires `offer_source`.
        offer_source (str | Unset):
        recheck_on (datetime.date | None | Unset):
    """

    country: str
    policy: BillingMarketRuleWritePolicy
    reason: str
    source_url: str | Unset = UNSET
    notify_customer: bool | Unset = True
    notice_days_before_due: int | Unset = 14
    auto_renew_offer: BillingMarketRuleWriteAutoRenewOffer | Unset = UNSET
    paypal_auto_renew_offer: BillingMarketRuleWritePaypalAutoRenewOffer | Unset = UNSET
    crypto_auto_renew_offer: BillingMarketRuleWriteCryptoAutoRenewOffer | Unset = UNSET
    offer_source: str | Unset = UNSET
    recheck_on: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        policy = self.policy.value

        reason = self.reason

        source_url = self.source_url

        notify_customer = self.notify_customer

        notice_days_before_due = self.notice_days_before_due

        auto_renew_offer: str | Unset = UNSET
        if not isinstance(self.auto_renew_offer, Unset):
            auto_renew_offer = self.auto_renew_offer.value

        paypal_auto_renew_offer: str | Unset = UNSET
        if not isinstance(self.paypal_auto_renew_offer, Unset):
            paypal_auto_renew_offer = self.paypal_auto_renew_offer.value

        crypto_auto_renew_offer: str | Unset = UNSET
        if not isinstance(self.crypto_auto_renew_offer, Unset):
            crypto_auto_renew_offer = self.crypto_auto_renew_offer.value

        offer_source = self.offer_source

        recheck_on: None | str | Unset
        if isinstance(self.recheck_on, Unset):
            recheck_on = UNSET
        elif isinstance(self.recheck_on, datetime.date):
            recheck_on = self.recheck_on.isoformat()
        else:
            recheck_on = self.recheck_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "policy": policy,
                "reason": reason,
            }
        )
        if source_url is not UNSET:
            field_dict["source_url"] = source_url
        if notify_customer is not UNSET:
            field_dict["notify_customer"] = notify_customer
        if notice_days_before_due is not UNSET:
            field_dict["notice_days_before_due"] = notice_days_before_due
        if auto_renew_offer is not UNSET:
            field_dict["auto_renew_offer"] = auto_renew_offer
        if paypal_auto_renew_offer is not UNSET:
            field_dict["paypal_auto_renew_offer"] = paypal_auto_renew_offer
        if crypto_auto_renew_offer is not UNSET:
            field_dict["crypto_auto_renew_offer"] = crypto_auto_renew_offer
        if offer_source is not UNSET:
            field_dict["offer_source"] = offer_source
        if recheck_on is not UNSET:
            field_dict["recheck_on"] = recheck_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        policy = BillingMarketRuleWritePolicy(d.pop("policy"))

        reason = d.pop("reason")

        source_url = d.pop("source_url", UNSET)

        notify_customer = d.pop("notify_customer", UNSET)

        notice_days_before_due = d.pop("notice_days_before_due", UNSET)

        _auto_renew_offer = d.pop("auto_renew_offer", UNSET)
        auto_renew_offer: BillingMarketRuleWriteAutoRenewOffer | Unset
        if isinstance(_auto_renew_offer, Unset):
            auto_renew_offer = UNSET
        else:
            auto_renew_offer = BillingMarketRuleWriteAutoRenewOffer(_auto_renew_offer)

        _paypal_auto_renew_offer = d.pop("paypal_auto_renew_offer", UNSET)
        paypal_auto_renew_offer: BillingMarketRuleWritePaypalAutoRenewOffer | Unset
        if isinstance(_paypal_auto_renew_offer, Unset):
            paypal_auto_renew_offer = UNSET
        else:
            paypal_auto_renew_offer = BillingMarketRuleWritePaypalAutoRenewOffer(_paypal_auto_renew_offer)

        _crypto_auto_renew_offer = d.pop("crypto_auto_renew_offer", UNSET)
        crypto_auto_renew_offer: BillingMarketRuleWriteCryptoAutoRenewOffer | Unset
        if isinstance(_crypto_auto_renew_offer, Unset):
            crypto_auto_renew_offer = UNSET
        else:
            crypto_auto_renew_offer = BillingMarketRuleWriteCryptoAutoRenewOffer(_crypto_auto_renew_offer)

        offer_source = d.pop("offer_source", UNSET)

        def _parse_recheck_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recheck_on_type_0 = datetime.date.fromisoformat(data)

                return recheck_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        recheck_on = _parse_recheck_on(d.pop("recheck_on", UNSET))

        billing_market_rule_write = cls(
            country=country,
            policy=policy,
            reason=reason,
            source_url=source_url,
            notify_customer=notify_customer,
            notice_days_before_due=notice_days_before_due,
            auto_renew_offer=auto_renew_offer,
            paypal_auto_renew_offer=paypal_auto_renew_offer,
            crypto_auto_renew_offer=crypto_auto_renew_offer,
            offer_source=offer_source,
            recheck_on=recheck_on,
        )

        billing_market_rule_write.additional_properties = d
        return billing_market_rule_write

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
