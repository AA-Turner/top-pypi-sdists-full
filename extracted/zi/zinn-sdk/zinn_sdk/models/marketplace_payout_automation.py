from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutAutomation")


@_attrs_define
class MarketplacePayoutAutomation:
    """The automatic payout run's business numbers (slice 2, owner ruling 2026-10-25) — one row, edited here with the
    change audit-logged, never a deploy.

        Attributes:
            crypto_payout_coin (str | Unset): The coin a crypto (NOWPayments → ChangeNOW PRO e-mail) payout is sent in.
            instant_enabled (bool | Unset):
            low_custody_threshold_minor (int | Unset):
            instant_min_completed_orders (int | Unset):
            instant_clean_days (int | Unset):
            stuck_sent_hours (int | Unset):
            stuck_run_hours (int | Unset):
            max_send_attempts (int | Unset):
            updated_by (str | Unset):
            updated_at (datetime.datetime | Unset):
    """

    crypto_payout_coin: str | Unset = UNSET
    instant_enabled: bool | Unset = UNSET
    low_custody_threshold_minor: int | Unset = UNSET
    instant_min_completed_orders: int | Unset = UNSET
    instant_clean_days: int | Unset = UNSET
    stuck_sent_hours: int | Unset = UNSET
    stuck_run_hours: int | Unset = UNSET
    max_send_attempts: int | Unset = UNSET
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        crypto_payout_coin = self.crypto_payout_coin

        instant_enabled = self.instant_enabled

        low_custody_threshold_minor = self.low_custody_threshold_minor

        instant_min_completed_orders = self.instant_min_completed_orders

        instant_clean_days = self.instant_clean_days

        stuck_sent_hours = self.stuck_sent_hours

        stuck_run_hours = self.stuck_run_hours

        max_send_attempts = self.max_send_attempts

        updated_by = self.updated_by

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if crypto_payout_coin is not UNSET:
            field_dict["crypto_payout_coin"] = crypto_payout_coin
        if instant_enabled is not UNSET:
            field_dict["instant_enabled"] = instant_enabled
        if low_custody_threshold_minor is not UNSET:
            field_dict["low_custody_threshold_minor"] = low_custody_threshold_minor
        if instant_min_completed_orders is not UNSET:
            field_dict["instant_min_completed_orders"] = instant_min_completed_orders
        if instant_clean_days is not UNSET:
            field_dict["instant_clean_days"] = instant_clean_days
        if stuck_sent_hours is not UNSET:
            field_dict["stuck_sent_hours"] = stuck_sent_hours
        if stuck_run_hours is not UNSET:
            field_dict["stuck_run_hours"] = stuck_run_hours
        if max_send_attempts is not UNSET:
            field_dict["max_send_attempts"] = max_send_attempts
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        crypto_payout_coin = d.pop("crypto_payout_coin", UNSET)

        instant_enabled = d.pop("instant_enabled", UNSET)

        low_custody_threshold_minor = d.pop("low_custody_threshold_minor", UNSET)

        instant_min_completed_orders = d.pop("instant_min_completed_orders", UNSET)

        instant_clean_days = d.pop("instant_clean_days", UNSET)

        stuck_sent_hours = d.pop("stuck_sent_hours", UNSET)

        stuck_run_hours = d.pop("stuck_run_hours", UNSET)

        max_send_attempts = d.pop("max_send_attempts", UNSET)

        updated_by = d.pop("updated_by", UNSET)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        marketplace_payout_automation = cls(
            crypto_payout_coin=crypto_payout_coin,
            instant_enabled=instant_enabled,
            low_custody_threshold_minor=low_custody_threshold_minor,
            instant_min_completed_orders=instant_min_completed_orders,
            instant_clean_days=instant_clean_days,
            stuck_sent_hours=stuck_sent_hours,
            stuck_run_hours=stuck_run_hours,
            max_send_attempts=max_send_attempts,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        marketplace_payout_automation.additional_properties = d
        return marketplace_payout_automation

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
