from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerAiCreditSettingsResult")


@_attrs_define
class ResellerAiCreditSettingsResult:
    """
    Attributes:
        low_pool_threshold_micros (int):
        auto_buy_enabled (bool):
        auto_buy_pack_code (str):
        auto_buy_monthly_cap_micros (int):
        is_low (bool):
    """

    low_pool_threshold_micros: int
    auto_buy_enabled: bool
    auto_buy_pack_code: str
    auto_buy_monthly_cap_micros: int
    is_low: bool

    def to_dict(self) -> dict[str, Any]:
        low_pool_threshold_micros = self.low_pool_threshold_micros

        auto_buy_enabled = self.auto_buy_enabled

        auto_buy_pack_code = self.auto_buy_pack_code

        auto_buy_monthly_cap_micros = self.auto_buy_monthly_cap_micros

        is_low = self.is_low

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "low_pool_threshold_micros": low_pool_threshold_micros,
                "auto_buy_enabled": auto_buy_enabled,
                "auto_buy_pack_code": auto_buy_pack_code,
                "auto_buy_monthly_cap_micros": auto_buy_monthly_cap_micros,
                "is_low": is_low,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        low_pool_threshold_micros = d.pop("low_pool_threshold_micros")

        auto_buy_enabled = d.pop("auto_buy_enabled")

        auto_buy_pack_code = d.pop("auto_buy_pack_code")

        auto_buy_monthly_cap_micros = d.pop("auto_buy_monthly_cap_micros")

        is_low = d.pop("is_low")

        reseller_ai_credit_settings_result = cls(
            low_pool_threshold_micros=low_pool_threshold_micros,
            auto_buy_enabled=auto_buy_enabled,
            auto_buy_pack_code=auto_buy_pack_code,
            auto_buy_monthly_cap_micros=auto_buy_monthly_cap_micros,
            is_low=is_low,
        )

        return reseller_ai_credit_settings_result
