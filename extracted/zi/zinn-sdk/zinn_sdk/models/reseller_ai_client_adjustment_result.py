from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerAiClientAdjustmentResult")


@_attrs_define
class ResellerAiClientAdjustmentResult:
    """
    Attributes:
        pool_balance_micros (int):
        client_balance_micros (int):
        typical_calls (int): Roughly how many AI questions the client's new balance buys. An **illustration** — a long
            article costs many times a short question.
    """

    pool_balance_micros: int
    client_balance_micros: int
    typical_calls: int

    def to_dict(self) -> dict[str, Any]:
        pool_balance_micros = self.pool_balance_micros

        client_balance_micros = self.client_balance_micros

        typical_calls = self.typical_calls

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pool_balance_micros": pool_balance_micros,
                "client_balance_micros": client_balance_micros,
                "typical_calls": typical_calls,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pool_balance_micros = d.pop("pool_balance_micros")

        client_balance_micros = d.pop("client_balance_micros")

        typical_calls = d.pop("typical_calls")

        reseller_ai_client_adjustment_result = cls(
            pool_balance_micros=pool_balance_micros,
            client_balance_micros=client_balance_micros,
            typical_calls=typical_calls,
        )

        return reseller_ai_client_adjustment_result
