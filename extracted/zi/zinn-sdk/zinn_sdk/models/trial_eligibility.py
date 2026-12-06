from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_eligibility_reason import TrialEligibilityReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.trial_eligibility_crypto_prepay_type_0 import TrialEligibilityCryptoPrepayType0
    from ..models.trial_upgrade_offer import TrialUpgradeOffer


T = TypeVar("T", bound="TrialEligibility")


@_attrs_define
class TrialEligibility:
    """
    Attributes:
        plan_code (str):
        eligible (bool):
        reason (TrialEligibilityReason): Empty when eligible. `used_by_you_or_company`: the free-trial abuse guard would
            refuse — the same person or company already had a trial or paid on another account. Never says which identifier
            matched. `awaiting_provider_plan` (A267, ANS-267): a reseller's client whose provider has not set up a plan for
            it; it starts no trial on any line until the provider does.
        duration_days (int | None | Unset):
        max_sites (int | None | Unset):
        requires_card (bool | Unset):
        card_on_file (bool | Unset): ⚖️ 2026-10-21 (ZEAB2): a verified payment method we can charge off-session later is
            already on file for this org (a Stripe card, wallet, SEPA, Link, Revolut Pay or Amazon Pay mandate, or a vaulted
            PayPal account; never charged), so a `requires_card` trial can start without the card step. s1014 row 145: any
            gateway, not only Stripe.
        prepaid_on_file (bool | Unset): s1014 row 145 (owner 2026-10-31, "allow for crypto if possible"): the org has a
            SETTLED crypto deposit (NOWPayments wallet top-up) worth at least this plan's first monthly price in the same
            currency, which also lets a `requires_card` trial start. The credit stays in the wallet and pays the first month
            when the customer picks the plan.
        crypto_prepay (None | TrialEligibilityCryptoPrepayType0 | Unset): The crypto alternative to the card step:
            deposit `amount_minor` `currency` (the plan's first monthly price, never below the smallest wallet top-up; a
            settled deposit of the first month is what starts the trial) through `POST /v1/wallet/top-ups` with `gateway:
            nowpayments`. ⛔ Always `USD`, whatever the caller's currency: crypto is taken in US dollars only, and a USD
            deposit is measured against the plan's USD first month. `null` when the trial needs no card, the plan has no USD
            monthly price, or no crypto rail is enabled.
        template_code (str | Unset): The `TrialTemplate.code` this plan (and `campaign`, when given) resolves to; empty
            when none.
        upgrade (None | TrialUpgradeOffer | Unset): The plan the customer asked about, priced in their currency, so a
            refusal ends in a decision rather than a dead end.
            ⚖️ Owner instruction 2026-08-19: *"if they try to start a new trial, it should tell them you already trialed
            this product and offer to upgrade now to proper subs"*. Sent on **every** answer, not only ineligible ones, so
            the surface never needs a second call to turn a "no" into an offer. `null` when the plan has no active version
            or no price in this currency.
    """

    plan_code: str
    eligible: bool
    reason: TrialEligibilityReason
    duration_days: int | None | Unset = UNSET
    max_sites: int | None | Unset = UNSET
    requires_card: bool | Unset = UNSET
    card_on_file: bool | Unset = UNSET
    prepaid_on_file: bool | Unset = UNSET
    crypto_prepay: None | TrialEligibilityCryptoPrepayType0 | Unset = UNSET
    template_code: str | Unset = UNSET
    upgrade: None | TrialUpgradeOffer | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.trial_eligibility_crypto_prepay_type_0 import TrialEligibilityCryptoPrepayType0  # noqa: PLC0415
        from ..models.trial_upgrade_offer import TrialUpgradeOffer  # noqa: PLC0415

        plan_code = self.plan_code

        eligible = self.eligible

        reason = self.reason.value

        duration_days: int | None | Unset
        if isinstance(self.duration_days, Unset):
            duration_days = UNSET
        else:
            duration_days = self.duration_days

        max_sites: int | None | Unset
        if isinstance(self.max_sites, Unset):
            max_sites = UNSET
        else:
            max_sites = self.max_sites

        requires_card = self.requires_card

        card_on_file = self.card_on_file

        prepaid_on_file = self.prepaid_on_file

        crypto_prepay: dict[str, Any] | None | Unset
        if isinstance(self.crypto_prepay, Unset):
            crypto_prepay = UNSET
        elif isinstance(self.crypto_prepay, TrialEligibilityCryptoPrepayType0):
            crypto_prepay = self.crypto_prepay.to_dict()
        else:
            crypto_prepay = self.crypto_prepay

        template_code = self.template_code

        upgrade: dict[str, Any] | None | Unset
        if isinstance(self.upgrade, Unset):
            upgrade = UNSET
        elif isinstance(self.upgrade, TrialUpgradeOffer):
            upgrade = self.upgrade.to_dict()
        else:
            upgrade = self.upgrade

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "eligible": eligible,
                "reason": reason,
            }
        )
        if duration_days is not UNSET:
            field_dict["duration_days"] = duration_days
        if max_sites is not UNSET:
            field_dict["max_sites"] = max_sites
        if requires_card is not UNSET:
            field_dict["requires_card"] = requires_card
        if card_on_file is not UNSET:
            field_dict["card_on_file"] = card_on_file
        if prepaid_on_file is not UNSET:
            field_dict["prepaid_on_file"] = prepaid_on_file
        if crypto_prepay is not UNSET:
            field_dict["crypto_prepay"] = crypto_prepay
        if template_code is not UNSET:
            field_dict["template_code"] = template_code
        if upgrade is not UNSET:
            field_dict["upgrade"] = upgrade

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.trial_eligibility_crypto_prepay_type_0 import TrialEligibilityCryptoPrepayType0  # noqa: PLC0415
        from ..models.trial_upgrade_offer import TrialUpgradeOffer  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        eligible = d.pop("eligible")

        reason = TrialEligibilityReason(d.pop("reason"))

        def _parse_duration_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_days = _parse_duration_days(d.pop("duration_days", UNSET))

        def _parse_max_sites(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_sites = _parse_max_sites(d.pop("max_sites", UNSET))

        requires_card = d.pop("requires_card", UNSET)

        card_on_file = d.pop("card_on_file", UNSET)

        prepaid_on_file = d.pop("prepaid_on_file", UNSET)

        def _parse_crypto_prepay(data: object) -> None | TrialEligibilityCryptoPrepayType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                crypto_prepay_type_0 = TrialEligibilityCryptoPrepayType0.from_dict(data)

                return crypto_prepay_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TrialEligibilityCryptoPrepayType0 | Unset, data)

        crypto_prepay = _parse_crypto_prepay(d.pop("crypto_prepay", UNSET))

        template_code = d.pop("template_code", UNSET)

        def _parse_upgrade(data: object) -> None | TrialUpgradeOffer | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                upgrade_type_1 = TrialUpgradeOffer.from_dict(data)

                return upgrade_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TrialUpgradeOffer | Unset, data)

        upgrade = _parse_upgrade(d.pop("upgrade", UNSET))

        trial_eligibility = cls(
            plan_code=plan_code,
            eligible=eligible,
            reason=reason,
            duration_days=duration_days,
            max_sites=max_sites,
            requires_card=requires_card,
            card_on_file=card_on_file,
            prepaid_on_file=prepaid_on_file,
            crypto_prepay=crypto_prepay,
            template_code=template_code,
            upgrade=upgrade,
        )

        trial_eligibility.additional_properties = d
        return trial_eligibility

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
