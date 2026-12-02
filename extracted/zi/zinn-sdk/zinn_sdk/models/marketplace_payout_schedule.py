from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_payout_schedule_instant_type_0 import MarketplacePayoutScheduleInstantType0


T = TypeVar("T", bound="MarketplacePayoutSchedule")


@_attrs_define
class MarketplacePayoutSchedule:
    """
    Attributes:
        next_run_at (datetime.datetime): The next automatic payout run — Fridays 10:00 UTC.
        minimum_minor (int): Below this a balance rolls over to the next run (US$50).
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        instant (MarketplacePayoutScheduleInstantType0 | None | Unset): The instant tier, evaluated live — `null` when
            the caller is not a seller. Eligible sellers (20+ completed orders, no refund, dispute or chargeback in 90 days)
            are paid when a sale completes instead of on Friday.
    """

    next_run_at: datetime.datetime
    minimum_minor: int
    currency: str
    instant: MarketplacePayoutScheduleInstantType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_payout_schedule_instant_type_0 import MarketplacePayoutScheduleInstantType0  # noqa: PLC0415

        next_run_at = self.next_run_at.isoformat()

        minimum_minor = self.minimum_minor

        currency = self.currency

        instant: dict[str, Any] | None | Unset
        if isinstance(self.instant, Unset):
            instant = UNSET
        elif isinstance(self.instant, MarketplacePayoutScheduleInstantType0):
            instant = self.instant.to_dict()
        else:
            instant = self.instant

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "next_run_at": next_run_at,
                "minimum_minor": minimum_minor,
                "currency": currency,
            }
        )
        if instant is not UNSET:
            field_dict["instant"] = instant

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_schedule_instant_type_0 import MarketplacePayoutScheduleInstantType0  # noqa: PLC0415

        d = dict(src_dict)
        next_run_at = datetime.datetime.fromisoformat(d.pop("next_run_at"))

        minimum_minor = d.pop("minimum_minor")

        currency = d.pop("currency")

        def _parse_instant(data: object) -> MarketplacePayoutScheduleInstantType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                instant_type_0 = MarketplacePayoutScheduleInstantType0.from_dict(data)

                return instant_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePayoutScheduleInstantType0 | None | Unset, data)

        instant = _parse_instant(d.pop("instant", UNSET))

        marketplace_payout_schedule = cls(
            next_run_at=next_run_at,
            minimum_minor=minimum_minor,
            currency=currency,
            instant=instant,
        )

        marketplace_payout_schedule.additional_properties = d
        return marketplace_payout_schedule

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
