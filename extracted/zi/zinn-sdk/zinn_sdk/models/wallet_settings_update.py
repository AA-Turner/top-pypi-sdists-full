from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.wallet_settings_update_auto_topup_rail import WalletSettingsUpdateAutoTopupRail
from ..models.wallet_settings_update_auto_topup_schedule import WalletSettingsUpdateAutoTopupSchedule
from ..types import UNSET, Unset

T = TypeVar("T", bound="WalletSettingsUpdate")


@_attrs_define
class WalletSettingsUpdate:
    """Changes to the customer's own settings. ⛔ Switching `auto_topup_enabled` on without an `auto_topup_amount_minor` is
    a 422: an armed rule with no amount would fire on every sweep, charge nothing and never clear its own trigger.

        Attributes:
            low_balance_threshold_minor (int | Unset): Warn below this; `0` = our default (the warning cannot be switched
                off).
            auto_topup_enabled (bool | Unset):
            auto_topup_trigger_minor (int | Unset):
            auto_topup_amount_minor (int | Unset):
            auto_topup_payment_method_id (None | Unset | UUID):
            auto_topup_monthly_cap_minor (int | Unset):
            auto_topup_rail (WalletSettingsUpdateAutoTopupRail | Unset): Absent = keep. `crypto` is a 422 outside USD.
                `paypal_subscription` is set by the customer's PayPal approval, never by this request.
            auto_topup_schedule (WalletSettingsUpdateAutoTopupSchedule | Unset): Absent = keep. A schedule with any rail
                other than `crypto` is a 422 (`refusal.wallet.scheduleCryptoOnly`); moving a scheduled rule to `saved_method`
                clears it. A new schedule sends its first invoice on the next sweep.
    """

    low_balance_threshold_minor: int | Unset = UNSET
    auto_topup_enabled: bool | Unset = UNSET
    auto_topup_trigger_minor: int | Unset = UNSET
    auto_topup_amount_minor: int | Unset = UNSET
    auto_topup_payment_method_id: None | Unset | UUID = UNSET
    auto_topup_monthly_cap_minor: int | Unset = UNSET
    auto_topup_rail: WalletSettingsUpdateAutoTopupRail | Unset = UNSET
    auto_topup_schedule: WalletSettingsUpdateAutoTopupSchedule | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        low_balance_threshold_minor = self.low_balance_threshold_minor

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

        auto_topup_monthly_cap_minor = self.auto_topup_monthly_cap_minor

        auto_topup_rail: str | Unset = UNSET
        if not isinstance(self.auto_topup_rail, Unset):
            auto_topup_rail = self.auto_topup_rail.value

        auto_topup_schedule: str | Unset = UNSET
        if not isinstance(self.auto_topup_schedule, Unset):
            auto_topup_schedule = self.auto_topup_schedule.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if low_balance_threshold_minor is not UNSET:
            field_dict["low_balance_threshold_minor"] = low_balance_threshold_minor
        if auto_topup_enabled is not UNSET:
            field_dict["auto_topup_enabled"] = auto_topup_enabled
        if auto_topup_trigger_minor is not UNSET:
            field_dict["auto_topup_trigger_minor"] = auto_topup_trigger_minor
        if auto_topup_amount_minor is not UNSET:
            field_dict["auto_topup_amount_minor"] = auto_topup_amount_minor
        if auto_topup_payment_method_id is not UNSET:
            field_dict["auto_topup_payment_method_id"] = auto_topup_payment_method_id
        if auto_topup_monthly_cap_minor is not UNSET:
            field_dict["auto_topup_monthly_cap_minor"] = auto_topup_monthly_cap_minor
        if auto_topup_rail is not UNSET:
            field_dict["auto_topup_rail"] = auto_topup_rail
        if auto_topup_schedule is not UNSET:
            field_dict["auto_topup_schedule"] = auto_topup_schedule

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        low_balance_threshold_minor = d.pop("low_balance_threshold_minor", UNSET)

        auto_topup_enabled = d.pop("auto_topup_enabled", UNSET)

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

        auto_topup_monthly_cap_minor = d.pop("auto_topup_monthly_cap_minor", UNSET)

        _auto_topup_rail = d.pop("auto_topup_rail", UNSET)
        auto_topup_rail: WalletSettingsUpdateAutoTopupRail | Unset
        if isinstance(_auto_topup_rail, Unset):
            auto_topup_rail = UNSET
        else:
            auto_topup_rail = WalletSettingsUpdateAutoTopupRail(_auto_topup_rail)

        _auto_topup_schedule = d.pop("auto_topup_schedule", UNSET)
        auto_topup_schedule: WalletSettingsUpdateAutoTopupSchedule | Unset
        if isinstance(_auto_topup_schedule, Unset):
            auto_topup_schedule = UNSET
        else:
            auto_topup_schedule = WalletSettingsUpdateAutoTopupSchedule(_auto_topup_schedule)

        wallet_settings_update = cls(
            low_balance_threshold_minor=low_balance_threshold_minor,
            auto_topup_enabled=auto_topup_enabled,
            auto_topup_trigger_minor=auto_topup_trigger_minor,
            auto_topup_amount_minor=auto_topup_amount_minor,
            auto_topup_payment_method_id=auto_topup_payment_method_id,
            auto_topup_monthly_cap_minor=auto_topup_monthly_cap_minor,
            auto_topup_rail=auto_topup_rail,
            auto_topup_schedule=auto_topup_schedule,
        )

        wallet_settings_update.additional_properties = d
        return wallet_settings_update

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
