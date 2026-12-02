from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_trial_credit_reason import ComputeTrialCreditReason
from ..models.compute_trial_credit_via_type_1 import ComputeTrialCreditViaType1
from ..models.compute_trial_credit_via_type_2_type_1 import ComputeTrialCreditViaType2Type1
from ..models.compute_trial_credit_via_type_3_type_1 import ComputeTrialCreditViaType3Type1

T = TypeVar("T", bound="ComputeTrialCredit")


@_attrs_define
class ComputeTrialCredit:
    """
    Attributes:
        eligible (bool):
        reason (ComputeTrialCreditReason): Why the credit cannot be claimed, empty when it can. email_not_verified and
            no_card are steps the customer can take; no_card means no verified payment route yet (a card or PayPal on file,
            checked and never charged, or a crypto top-up of at least $5).
        claimed (bool):
        offer_minor (int | None): The credit a claim gives now, minor units of currency.
        remaining_minor (int | None): What is left of a claimed credit, minor units of currency.
        currency (str):
        used_up (bool):
        held (bool): The first real charge on the card or PayPal was declined, so the remaining credit is frozen and the
            trial server is powered off until a working payment method is added or a payment goes through.
        expires_at (datetime.datetime | None): When a claimed credit stops being spendable (the end of day 14).
        via (ComputeTrialCreditViaType1 | ComputeTrialCreditViaType2Type1 | ComputeTrialCreditViaType3Type1 | None): How
            the organisation proved a payment route; null when it has none.
    """

    eligible: bool
    reason: ComputeTrialCreditReason
    claimed: bool
    offer_minor: int | None
    remaining_minor: int | None
    currency: str
    used_up: bool
    held: bool
    expires_at: datetime.datetime | None
    via: ComputeTrialCreditViaType1 | ComputeTrialCreditViaType2Type1 | ComputeTrialCreditViaType3Type1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        reason = self.reason.value

        claimed = self.claimed

        offer_minor: int | None
        offer_minor = self.offer_minor

        remaining_minor: int | None
        remaining_minor = self.remaining_minor

        currency = self.currency

        used_up = self.used_up

        held = self.held

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        via: None | str
        if isinstance(self.via, ComputeTrialCreditViaType1):
            via = self.via.value
        elif isinstance(self.via, ComputeTrialCreditViaType2Type1):
            via = self.via.value
        elif isinstance(self.via, ComputeTrialCreditViaType3Type1):
            via = self.via.value
        else:
            via = self.via

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "reason": reason,
                "claimed": claimed,
                "offer_minor": offer_minor,
                "remaining_minor": remaining_minor,
                "currency": currency,
                "used_up": used_up,
                "held": held,
                "expires_at": expires_at,
                "via": via,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        eligible = d.pop("eligible")

        reason = ComputeTrialCreditReason(d.pop("reason"))

        claimed = d.pop("claimed")

        def _parse_offer_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        offer_minor = _parse_offer_minor(d.pop("offer_minor"))

        def _parse_remaining_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        remaining_minor = _parse_remaining_minor(d.pop("remaining_minor"))

        currency = d.pop("currency")

        used_up = d.pop("used_up")

        held = d.pop("held")

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        def _parse_via(
            data: object,
        ) -> ComputeTrialCreditViaType1 | ComputeTrialCreditViaType2Type1 | ComputeTrialCreditViaType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                via_type_1 = ComputeTrialCreditViaType1(data)

                return via_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                via_type_2_type_1 = ComputeTrialCreditViaType2Type1(data)

                return via_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                via_type_3_type_1 = ComputeTrialCreditViaType3Type1(data)

                return via_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeTrialCreditViaType1 | ComputeTrialCreditViaType2Type1 | ComputeTrialCreditViaType3Type1 | None,
                data,
            )

        via = _parse_via(d.pop("via"))

        compute_trial_credit = cls(
            eligible=eligible,
            reason=reason,
            claimed=claimed,
            offer_minor=offer_minor,
            remaining_minor=remaining_minor,
            currency=currency,
            used_up=used_up,
            held=held,
            expires_at=expires_at,
            via=via,
        )

        compute_trial_credit.additional_properties = d
        return compute_trial_credit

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
