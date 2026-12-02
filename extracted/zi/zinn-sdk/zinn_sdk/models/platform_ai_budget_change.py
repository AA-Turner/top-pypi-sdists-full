from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformAiBudgetChange")


@_attrs_define
class PlatformAiBudgetChange:
    """⛔ Micros, never dollars — §2.8 forbids a float in the money path, and "$100.00" arriving as 99.99999999 is exactly
    that drift. The screen converts for display; the contract stays integer.

        Attributes:
            daily_usd_micros (int):  Example: 100000000.
            hourly_usd_micros (int): Must not exceed `daily_usd_micros` — a `422` if it does. Example: 10000000.
            fulfilment_reserve_usd_micros (int):  Example: 500000.
            assistant_hourly_message_cap (int | Unset): The Ask Zinn® abuse rate per clock hour. **Optional** — omitting it
                leaves the saved value alone, so changing the spend ceiling cannot silently rewrite the abuse rate from a screen
                nobody was looking at.

                ⛔ `minimum: 1`, not 0. Zero is not "no limit", it is "refuse every question" — the feature switched off through
                a control whose name says *rate*. The switch is `ZINN_ASSISTANT_ENABLED`; conflating the two turns off customer
                support for the whole estate while looking like a loosened throttle. Example: 300.
            assistant_daily_message_cap (int | Unset): The Ask Zinn® abuse rate per UTC day. Optional, as above. Example:
                2000.
    """

    daily_usd_micros: int
    hourly_usd_micros: int
    fulfilment_reserve_usd_micros: int
    assistant_hourly_message_cap: int | Unset = UNSET
    assistant_daily_message_cap: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        daily_usd_micros = self.daily_usd_micros

        hourly_usd_micros = self.hourly_usd_micros

        fulfilment_reserve_usd_micros = self.fulfilment_reserve_usd_micros

        assistant_hourly_message_cap = self.assistant_hourly_message_cap

        assistant_daily_message_cap = self.assistant_daily_message_cap

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "daily_usd_micros": daily_usd_micros,
                "hourly_usd_micros": hourly_usd_micros,
                "fulfilment_reserve_usd_micros": fulfilment_reserve_usd_micros,
            }
        )
        if assistant_hourly_message_cap is not UNSET:
            field_dict["assistant_hourly_message_cap"] = assistant_hourly_message_cap
        if assistant_daily_message_cap is not UNSET:
            field_dict["assistant_daily_message_cap"] = assistant_daily_message_cap

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        daily_usd_micros = d.pop("daily_usd_micros")

        hourly_usd_micros = d.pop("hourly_usd_micros")

        fulfilment_reserve_usd_micros = d.pop("fulfilment_reserve_usd_micros")

        assistant_hourly_message_cap = d.pop("assistant_hourly_message_cap", UNSET)

        assistant_daily_message_cap = d.pop("assistant_daily_message_cap", UNSET)

        platform_ai_budget_change = cls(
            daily_usd_micros=daily_usd_micros,
            hourly_usd_micros=hourly_usd_micros,
            fulfilment_reserve_usd_micros=fulfilment_reserve_usd_micros,
            assistant_hourly_message_cap=assistant_hourly_message_cap,
            assistant_daily_message_cap=assistant_daily_message_cap,
        )

        platform_ai_budget_change.additional_properties = d
        return platform_ai_budget_change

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
