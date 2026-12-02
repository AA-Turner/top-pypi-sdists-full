from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerAiClientAdjustment")


@_attrs_define
class ResellerAiClientAdjustment:
    """
    Attributes:
        delta_micros (int): Signed USD micros. Positive gives credit to the client, negative takes unspent credit back.
            Zero is refused — a ledger row that means nothing.
        reason (str): Why. Required, for the same reason a staff adjustment requires one: a movement of somebody's money
            with no stated cause is unanswerable three months later.
    """

    delta_micros: int
    reason: str

    def to_dict(self) -> dict[str, Any]:
        delta_micros = self.delta_micros

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "delta_micros": delta_micros,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        delta_micros = d.pop("delta_micros")

        reason = d.pop("reason")

        reseller_ai_client_adjustment = cls(
            delta_micros=delta_micros,
            reason=reason,
        )

        return reseller_ai_client_adjustment
