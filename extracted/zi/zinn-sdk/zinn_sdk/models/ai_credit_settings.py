from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiCreditSettings")


@_attrs_define
class AiCreditSettings:
    """The customer's standing instruction about topping up, and what has become of it.

    Owner, 2026-08-24, reading `/ai` on production: *"The auto top section doesnt allow you to select when my balance
    reaches x (min should be $5) recharge with x amount. Its just a toggle with no settings."* Two of the fields he
    asked for already existed here and the screen never sent them, which is why it looked like a bare toggle while the
    model looked finished.

        Attributes:
            auto_topup_enabled (bool): **Off** until the customer turns it on. A default of `true` would charge a card
                nobody clicked, work perfectly, and raise no error.
            auto_topup_pack_code (str): Blank means the cheapest pack, resolved at run time.
            auto_topup_threshold_micros (int): Buy below this. `0` means use the same low-balance threshold the banner uses,
                so a customer who never touched this gets one consistent idea of "low".
            auto_topup_monthly_cap_micros (int): The most automatic top-up may spend in one calendar month. `0` means the
                computed default (four packs). The hourly cooldown bounds the *rate* — 24 attempts a day, which on the $200 pack
                is $4,800 — and nothing bounded the *spend* until this.
            effective_threshold_micros (int): What the engine will actually use, with the `0` fallbacks resolved. Sent so
                the screen can show the real number rather than an empty box, and so a client never re-implements the fallback
                rule for money.
            effective_monthly_cap_micros (int):
            min_threshold_micros (int): The lowest threshold the engine accepts — $5, an owner ruling. Sent so an input's
                `min` and the engine's refusal cannot disagree.
            auto_topup_paused (bool): True when the retry ladder gave up. Owner ruling 2026-08-24: a declined charge is
                retried at +1h and +6h, then automatic top-up **pauses itself** and the customer is told. It restarts only when
                they save these settings again — an automatic resume walks back into the same declining card on a slower clock.
            auto_topup_last_error (str): The reason we authored for the last failed attempt, for the customer to act on.
                Never a gateway credential or a raw provider string.
            auto_topup_failure_count (int): Consecutive failures. Reset by a success or by saving these settings.
            auto_topup_spent_this_month_micros (int): What automatic top-up has already bought this calendar month, so the
                ceiling can be seen being approached rather than discovered by the feature stopping.
            auto_topup_paused_at (datetime.datetime | None | Unset):
    """

    auto_topup_enabled: bool
    auto_topup_pack_code: str
    auto_topup_threshold_micros: int
    auto_topup_monthly_cap_micros: int
    effective_threshold_micros: int
    effective_monthly_cap_micros: int
    min_threshold_micros: int
    auto_topup_paused: bool
    auto_topup_last_error: str
    auto_topup_failure_count: int
    auto_topup_spent_this_month_micros: int
    auto_topup_paused_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto_topup_enabled = self.auto_topup_enabled

        auto_topup_pack_code = self.auto_topup_pack_code

        auto_topup_threshold_micros = self.auto_topup_threshold_micros

        auto_topup_monthly_cap_micros = self.auto_topup_monthly_cap_micros

        effective_threshold_micros = self.effective_threshold_micros

        effective_monthly_cap_micros = self.effective_monthly_cap_micros

        min_threshold_micros = self.min_threshold_micros

        auto_topup_paused = self.auto_topup_paused

        auto_topup_last_error = self.auto_topup_last_error

        auto_topup_failure_count = self.auto_topup_failure_count

        auto_topup_spent_this_month_micros = self.auto_topup_spent_this_month_micros

        auto_topup_paused_at: None | str | Unset
        if isinstance(self.auto_topup_paused_at, Unset):
            auto_topup_paused_at = UNSET
        elif isinstance(self.auto_topup_paused_at, datetime.datetime):
            auto_topup_paused_at = self.auto_topup_paused_at.isoformat()
        else:
            auto_topup_paused_at = self.auto_topup_paused_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "auto_topup_enabled": auto_topup_enabled,
                "auto_topup_pack_code": auto_topup_pack_code,
                "auto_topup_threshold_micros": auto_topup_threshold_micros,
                "auto_topup_monthly_cap_micros": auto_topup_monthly_cap_micros,
                "effective_threshold_micros": effective_threshold_micros,
                "effective_monthly_cap_micros": effective_monthly_cap_micros,
                "min_threshold_micros": min_threshold_micros,
                "auto_topup_paused": auto_topup_paused,
                "auto_topup_last_error": auto_topup_last_error,
                "auto_topup_failure_count": auto_topup_failure_count,
                "auto_topup_spent_this_month_micros": auto_topup_spent_this_month_micros,
            }
        )
        if auto_topup_paused_at is not UNSET:
            field_dict["auto_topup_paused_at"] = auto_topup_paused_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_topup_enabled = d.pop("auto_topup_enabled")

        auto_topup_pack_code = d.pop("auto_topup_pack_code")

        auto_topup_threshold_micros = d.pop("auto_topup_threshold_micros")

        auto_topup_monthly_cap_micros = d.pop("auto_topup_monthly_cap_micros")

        effective_threshold_micros = d.pop("effective_threshold_micros")

        effective_monthly_cap_micros = d.pop("effective_monthly_cap_micros")

        min_threshold_micros = d.pop("min_threshold_micros")

        auto_topup_paused = d.pop("auto_topup_paused")

        auto_topup_last_error = d.pop("auto_topup_last_error")

        auto_topup_failure_count = d.pop("auto_topup_failure_count")

        auto_topup_spent_this_month_micros = d.pop("auto_topup_spent_this_month_micros")

        def _parse_auto_topup_paused_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_topup_paused_at_type_0 = datetime.datetime.fromisoformat(data)

                return auto_topup_paused_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        auto_topup_paused_at = _parse_auto_topup_paused_at(d.pop("auto_topup_paused_at", UNSET))

        ai_credit_settings = cls(
            auto_topup_enabled=auto_topup_enabled,
            auto_topup_pack_code=auto_topup_pack_code,
            auto_topup_threshold_micros=auto_topup_threshold_micros,
            auto_topup_monthly_cap_micros=auto_topup_monthly_cap_micros,
            effective_threshold_micros=effective_threshold_micros,
            effective_monthly_cap_micros=effective_monthly_cap_micros,
            min_threshold_micros=min_threshold_micros,
            auto_topup_paused=auto_topup_paused,
            auto_topup_last_error=auto_topup_last_error,
            auto_topup_failure_count=auto_topup_failure_count,
            auto_topup_spent_this_month_micros=auto_topup_spent_this_month_micros,
            auto_topup_paused_at=auto_topup_paused_at,
        )

        ai_credit_settings.additional_properties = d
        return ai_credit_settings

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
