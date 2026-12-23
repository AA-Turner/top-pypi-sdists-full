from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.wallet_settings_auto_topup_paused_reason import WalletSettingsAutoTopupPausedReason
from ..models.wallet_settings_auto_topup_paypal_status import WalletSettingsAutoTopupPaypalStatus
from ..models.wallet_settings_auto_topup_rail import WalletSettingsAutoTopupRail
from ..models.wallet_settings_auto_topup_schedule import WalletSettingsAutoTopupSchedule
from ..types import UNSET, Unset

T = TypeVar("T", bound="WalletSettings")


@_attrs_define
class WalletSettings:
    """A customer's own low-balance warning and standing top-up instruction.

    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str):
        low_balance_threshold_minor (int): Warn when spendable credit falls below this. **`0` means our default**
            (`low_balance_threshold_default_minor`), never off: the low-credit warning is on by default, always. Judged
            after every spend from credit. Edge-triggered — one warning per crossing, re-armed once the balance recovers.
        low_balance_threshold_default_minor (int): The default a `0` threshold stands for, in this currency's minor
            units: USD 10.00 converted with the stored exchange rate and rounded up (ten whole units of the currency when no
            rate is stored).
        auto_topup_enabled (bool):
        auto_topup_trigger_minor (int | Unset): Buy more credit when the balance falls below this.
        auto_topup_amount_minor (int | Unset): How much to add when the rule fires.
        auto_topup_payment_method_id (None | Unset | UUID): Which saved method to charge. `null` uses the account's
            default.
        auto_topup_disarmed (bool | Unset): ⭐ **The state a customer most needs to see and can least infer.** A standing
            instruction switches itself off after three consecutive failures, and `auto_topup_enabled` stays `true` when it
            does — so a screen reading only that field shows a working rule that has silently stopped. Saving any settings
            clears it.
        auto_topup_last_failure (str | Unset): Why the last attempt failed, in words safe to show the customer.
        auto_topup_last_run_at (datetime.datetime | None | Unset):
        auto_topup_monthly_cap_minor (int | Unset): The most automatic top-ups may buy in one calendar month (UTC), in
            minor units; `0` means no monthly limit. A top-up that would pass it is skipped, never charged. A saved card
            from a market that forbids unattended card charges is likewise never charged automatically (PayPal still is).
        auto_topup_rail (WalletSettingsAutoTopupRail | Unset): How the automatic top-up is paid. `saved_method` charges
            the saved card when the balance falls below the trigger. `crypto` SENDS a crypto invoice (USD only) for the
            amount at the trigger, plus one reminder; nothing is credited until it is paid, and then the full amount is.
            `paypal_subscription` is a PayPal Subscription for a fixed amount on a schedule, never charged by the balance
            trigger.
        auto_topup_paused_reason (WalletSettingsAutoTopupPausedReason | Unset): Derived. Non-empty when the rule's rail
            cannot run in this currency, so the rule is PAUSED: nothing is charged and no other method is substituted.
            `crypto_usd_only` = the account switched off USD while the rule pays in crypto; choosing another rail (or
            switching back to USD) resumes it. The customer is e-mailed once per switch (`wallet.auto_topup_paused`).
        auto_topup_schedule (WalletSettingsAutoTopupSchedule | Unset): `""` = top up when the balance falls below the
            trigger. A schedule runs on the `crypto` rail only: on each due date a crypto invoice (USD only) for
            `auto_topup_amount_minor` is e-mailed with a pay link, whatever the balance, plus one reminder before the next
            date. Nothing is ever charged automatically and a due date missed by the sweep sends ONE invoice, never a
            backlog.
        auto_topup_next_due_at (datetime.datetime | None | Unset): When the next scheduled crypto invoice is sent;
            `null` without a schedule.
        auto_topup_paypal_status (WalletSettingsAutoTopupPaypalStatus | Unset): State of the PayPal top-up subscription
            on the `paypal_subscription` rail. `""` = none; `approval_pending` = created, waiting for the customer to
            approve at PayPal (nothing charged); `active` = PayPal adds credit on the schedule; `suspended` = PayPal paused
            it, nothing is credited until it re-activates.
    """

    org_id: UUID
    currency: str
    low_balance_threshold_minor: int
    low_balance_threshold_default_minor: int
    auto_topup_enabled: bool
    auto_topup_trigger_minor: int | Unset = UNSET
    auto_topup_amount_minor: int | Unset = UNSET
    auto_topup_payment_method_id: None | Unset | UUID = UNSET
    auto_topup_disarmed: bool | Unset = UNSET
    auto_topup_last_failure: str | Unset = UNSET
    auto_topup_last_run_at: datetime.datetime | None | Unset = UNSET
    auto_topup_monthly_cap_minor: int | Unset = UNSET
    auto_topup_rail: WalletSettingsAutoTopupRail | Unset = UNSET
    auto_topup_paused_reason: WalletSettingsAutoTopupPausedReason | Unset = UNSET
    auto_topup_schedule: WalletSettingsAutoTopupSchedule | Unset = UNSET
    auto_topup_next_due_at: datetime.datetime | None | Unset = UNSET
    auto_topup_paypal_status: WalletSettingsAutoTopupPaypalStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        currency = self.currency

        low_balance_threshold_minor = self.low_balance_threshold_minor

        low_balance_threshold_default_minor = self.low_balance_threshold_default_minor

        auto_topup_enabled = self.auto_topup_enabled

        auto_topup_trigger_minor = self.auto_topup_trigger_minor

        auto_topup_amount_minor = self.auto_topup_amount_minor

        auto_topup_payment_method_id: None | str | Unset
        if isinstance(self.auto_topup_payment_method_id, Unset):
            auto_topup_payment_method_id = UNSET
        elif isinstance(self.auto_topup_payment_method_id, UUID):
            auto_topup_payment_method_id = str(self.auto_topup_payment_method_id)
        else:
            auto_topup_payment_method_id = self.auto_topup_payment_method_id

        auto_topup_disarmed = self.auto_topup_disarmed

        auto_topup_last_failure = self.auto_topup_last_failure

        auto_topup_last_run_at: None | str | Unset
        if isinstance(self.auto_topup_last_run_at, Unset):
            auto_topup_last_run_at = UNSET
        elif isinstance(self.auto_topup_last_run_at, datetime.datetime):
            auto_topup_last_run_at = self.auto_topup_last_run_at.isoformat()
        else:
            auto_topup_last_run_at = self.auto_topup_last_run_at

        auto_topup_monthly_cap_minor = self.auto_topup_monthly_cap_minor

        auto_topup_rail: str | Unset = UNSET
        if not isinstance(self.auto_topup_rail, Unset):
            auto_topup_rail = self.auto_topup_rail.value

        auto_topup_paused_reason: str | Unset = UNSET
        if not isinstance(self.auto_topup_paused_reason, Unset):
            auto_topup_paused_reason = self.auto_topup_paused_reason.value

        auto_topup_schedule: str | Unset = UNSET
        if not isinstance(self.auto_topup_schedule, Unset):
            auto_topup_schedule = self.auto_topup_schedule.value

        auto_topup_next_due_at: None | str | Unset
        if isinstance(self.auto_topup_next_due_at, Unset):
            auto_topup_next_due_at = UNSET
        elif isinstance(self.auto_topup_next_due_at, datetime.datetime):
            auto_topup_next_due_at = self.auto_topup_next_due_at.isoformat()
        else:
            auto_topup_next_due_at = self.auto_topup_next_due_at

        auto_topup_paypal_status: str | Unset = UNSET
        if not isinstance(self.auto_topup_paypal_status, Unset):
            auto_topup_paypal_status = self.auto_topup_paypal_status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "currency": currency,
                "low_balance_threshold_minor": low_balance_threshold_minor,
                "low_balance_threshold_default_minor": low_balance_threshold_default_minor,
                "auto_topup_enabled": auto_topup_enabled,
            }
        )
        if auto_topup_trigger_minor is not UNSET:
            field_dict["auto_topup_trigger_minor"] = auto_topup_trigger_minor
        if auto_topup_amount_minor is not UNSET:
            field_dict["auto_topup_amount_minor"] = auto_topup_amount_minor
        if auto_topup_payment_method_id is not UNSET:
            field_dict["auto_topup_payment_method_id"] = auto_topup_payment_method_id
        if auto_topup_disarmed is not UNSET:
            field_dict["auto_topup_disarmed"] = auto_topup_disarmed
        if auto_topup_last_failure is not UNSET:
            field_dict["auto_topup_last_failure"] = auto_topup_last_failure
        if auto_topup_last_run_at is not UNSET:
            field_dict["auto_topup_last_run_at"] = auto_topup_last_run_at
        if auto_topup_monthly_cap_minor is not UNSET:
            field_dict["auto_topup_monthly_cap_minor"] = auto_topup_monthly_cap_minor
        if auto_topup_rail is not UNSET:
            field_dict["auto_topup_rail"] = auto_topup_rail
        if auto_topup_paused_reason is not UNSET:
            field_dict["auto_topup_paused_reason"] = auto_topup_paused_reason
        if auto_topup_schedule is not UNSET:
            field_dict["auto_topup_schedule"] = auto_topup_schedule
        if auto_topup_next_due_at is not UNSET:
            field_dict["auto_topup_next_due_at"] = auto_topup_next_due_at
        if auto_topup_paypal_status is not UNSET:
            field_dict["auto_topup_paypal_status"] = auto_topup_paypal_status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        currency = d.pop("currency")

        low_balance_threshold_minor = d.pop("low_balance_threshold_minor")

        low_balance_threshold_default_minor = d.pop("low_balance_threshold_default_minor")

        auto_topup_enabled = d.pop("auto_topup_enabled")

        auto_topup_trigger_minor = d.pop("auto_topup_trigger_minor", UNSET)

        auto_topup_amount_minor = d.pop("auto_topup_amount_minor", UNSET)

        def _parse_auto_topup_payment_method_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_topup_payment_method_id_type_0 = UUID(data)

                return auto_topup_payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        auto_topup_payment_method_id = _parse_auto_topup_payment_method_id(d.pop("auto_topup_payment_method_id", UNSET))

        auto_topup_disarmed = d.pop("auto_topup_disarmed", UNSET)

        auto_topup_last_failure = d.pop("auto_topup_last_failure", UNSET)

        def _parse_auto_topup_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_topup_last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return auto_topup_last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        auto_topup_last_run_at = _parse_auto_topup_last_run_at(d.pop("auto_topup_last_run_at", UNSET))

        auto_topup_monthly_cap_minor = d.pop("auto_topup_monthly_cap_minor", UNSET)

        _auto_topup_rail = d.pop("auto_topup_rail", UNSET)
        auto_topup_rail: WalletSettingsAutoTopupRail | Unset
        if isinstance(_auto_topup_rail, Unset):
            auto_topup_rail = UNSET
        else:
            auto_topup_rail = WalletSettingsAutoTopupRail(_auto_topup_rail)

        _auto_topup_paused_reason = d.pop("auto_topup_paused_reason", UNSET)
        auto_topup_paused_reason: WalletSettingsAutoTopupPausedReason | Unset
        if isinstance(_auto_topup_paused_reason, Unset):
            auto_topup_paused_reason = UNSET
        else:
            auto_topup_paused_reason = WalletSettingsAutoTopupPausedReason(_auto_topup_paused_reason)

        _auto_topup_schedule = d.pop("auto_topup_schedule", UNSET)
        auto_topup_schedule: WalletSettingsAutoTopupSchedule | Unset
        if isinstance(_auto_topup_schedule, Unset):
            auto_topup_schedule = UNSET
        else:
            auto_topup_schedule = WalletSettingsAutoTopupSchedule(_auto_topup_schedule)

        def _parse_auto_topup_next_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_topup_next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return auto_topup_next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        auto_topup_next_due_at = _parse_auto_topup_next_due_at(d.pop("auto_topup_next_due_at", UNSET))

        _auto_topup_paypal_status = d.pop("auto_topup_paypal_status", UNSET)
        auto_topup_paypal_status: WalletSettingsAutoTopupPaypalStatus | Unset
        if isinstance(_auto_topup_paypal_status, Unset):
            auto_topup_paypal_status = UNSET
        else:
            auto_topup_paypal_status = WalletSettingsAutoTopupPaypalStatus(_auto_topup_paypal_status)

        wallet_settings = cls(
            org_id=org_id,
            currency=currency,
            low_balance_threshold_minor=low_balance_threshold_minor,
            low_balance_threshold_default_minor=low_balance_threshold_default_minor,
            auto_topup_enabled=auto_topup_enabled,
            auto_topup_trigger_minor=auto_topup_trigger_minor,
            auto_topup_amount_minor=auto_topup_amount_minor,
            auto_topup_payment_method_id=auto_topup_payment_method_id,
            auto_topup_disarmed=auto_topup_disarmed,
            auto_topup_last_failure=auto_topup_last_failure,
            auto_topup_last_run_at=auto_topup_last_run_at,
            auto_topup_monthly_cap_minor=auto_topup_monthly_cap_minor,
            auto_topup_rail=auto_topup_rail,
            auto_topup_paused_reason=auto_topup_paused_reason,
            auto_topup_schedule=auto_topup_schedule,
            auto_topup_next_due_at=auto_topup_next_due_at,
            auto_topup_paypal_status=auto_topup_paypal_status,
        )

        wallet_settings.additional_properties = d
        return wallet_settings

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
