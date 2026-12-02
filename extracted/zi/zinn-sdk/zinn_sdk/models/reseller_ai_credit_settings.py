from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerAiCreditSettings")


@_attrs_define
class ResellerAiCreditSettings:
    """
    Attributes:
        low_pool_threshold_micros (int): `0` = derive it from what you allocate.
        auto_buy_enabled (bool): Buy a pack from Zinn® automatically when your pool cannot cover a client's purchase.
            Off unless you turn it on — it charges your card with nobody watching.
        auto_buy_pack_code (str | Unset): Blank = the smallest pack that covers the shortfall, resolved when it fires.
        auto_buy_monthly_cap_micros (int | Unset): `0` = four of the chosen pack. A cooldown is not a ceiling.
    """

    low_pool_threshold_micros: int
    auto_buy_enabled: bool
    auto_buy_pack_code: str | Unset = UNSET
    auto_buy_monthly_cap_micros: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        low_pool_threshold_micros = self.low_pool_threshold_micros

        auto_buy_enabled = self.auto_buy_enabled

        auto_buy_pack_code = self.auto_buy_pack_code

        auto_buy_monthly_cap_micros = self.auto_buy_monthly_cap_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "low_pool_threshold_micros": low_pool_threshold_micros,
                "auto_buy_enabled": auto_buy_enabled,
            }
        )
        if auto_buy_pack_code is not UNSET:
            field_dict["auto_buy_pack_code"] = auto_buy_pack_code
        if auto_buy_monthly_cap_micros is not UNSET:
            field_dict["auto_buy_monthly_cap_micros"] = auto_buy_monthly_cap_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        low_pool_threshold_micros = d.pop("low_pool_threshold_micros")

        auto_buy_enabled = d.pop("auto_buy_enabled")

        auto_buy_pack_code = d.pop("auto_buy_pack_code", UNSET)

        auto_buy_monthly_cap_micros = d.pop("auto_buy_monthly_cap_micros", UNSET)

        reseller_ai_credit_settings = cls(
            low_pool_threshold_micros=low_pool_threshold_micros,
            auto_buy_enabled=auto_buy_enabled,
            auto_buy_pack_code=auto_buy_pack_code,
            auto_buy_monthly_cap_micros=auto_buy_monthly_cap_micros,
        )

        return reseller_ai_credit_settings
