from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerAiPool")


@_attrs_define
class ResellerAiPool:
    """
    Attributes:
        balance_micros (int): What is left in your pool, USD micros. This is a balance on the same AI credit ledger your
            clients use — there is no separate pool store to reconcile against.
        threshold_micros (int): The resolved low-pool line: yours if you set one, otherwise two allocations' worth of
            what you actually allocate. `0` when you have allocated nothing yet.
        is_low (bool): `false` when there is no basis for a threshold, not just when the pool is healthy — a reseller
            who has allocated nothing is not in trouble.
        client_count (int):
        allocated_micros (int): Everything you have ever moved out of the pool into a client, USD micros.
        auto_buy_enabled (bool):
        auto_buy_pack_code (str):
        auto_buy_spent_this_month_micros (int): What automatic buying has committed this calendar month. Counts only
            packs the automation bought — a pack you buy by hand does not eat the ceiling you set on it.
        auto_buy_monthly_cap_micros (int):
    """

    balance_micros: int
    threshold_micros: int
    is_low: bool
    client_count: int
    allocated_micros: int
    auto_buy_enabled: bool
    auto_buy_pack_code: str
    auto_buy_spent_this_month_micros: int
    auto_buy_monthly_cap_micros: int

    def to_dict(self) -> dict[str, Any]:
        balance_micros = self.balance_micros

        threshold_micros = self.threshold_micros

        is_low = self.is_low

        client_count = self.client_count

        allocated_micros = self.allocated_micros

        auto_buy_enabled = self.auto_buy_enabled

        auto_buy_pack_code = self.auto_buy_pack_code

        auto_buy_spent_this_month_micros = self.auto_buy_spent_this_month_micros

        auto_buy_monthly_cap_micros = self.auto_buy_monthly_cap_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "balance_micros": balance_micros,
                "threshold_micros": threshold_micros,
                "is_low": is_low,
                "client_count": client_count,
                "allocated_micros": allocated_micros,
                "auto_buy_enabled": auto_buy_enabled,
                "auto_buy_pack_code": auto_buy_pack_code,
                "auto_buy_spent_this_month_micros": auto_buy_spent_this_month_micros,
                "auto_buy_monthly_cap_micros": auto_buy_monthly_cap_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        balance_micros = d.pop("balance_micros")

        threshold_micros = d.pop("threshold_micros")

        is_low = d.pop("is_low")

        client_count = d.pop("client_count")

        allocated_micros = d.pop("allocated_micros")

        auto_buy_enabled = d.pop("auto_buy_enabled")

        auto_buy_pack_code = d.pop("auto_buy_pack_code")

        auto_buy_spent_this_month_micros = d.pop("auto_buy_spent_this_month_micros")

        auto_buy_monthly_cap_micros = d.pop("auto_buy_monthly_cap_micros")

        reseller_ai_pool = cls(
            balance_micros=balance_micros,
            threshold_micros=threshold_micros,
            is_low=is_low,
            client_count=client_count,
            allocated_micros=allocated_micros,
            auto_buy_enabled=auto_buy_enabled,
            auto_buy_pack_code=auto_buy_pack_code,
            auto_buy_spent_this_month_micros=auto_buy_spent_this_month_micros,
            auto_buy_monthly_cap_micros=auto_buy_monthly_cap_micros,
        )

        return reseller_ai_pool
