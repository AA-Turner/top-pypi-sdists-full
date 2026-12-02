from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_usage_settlement_outcome import ComputeUsageSettlementOutcome

T = TypeVar("T", bound="ComputeUsageSettlement")


@_attrs_define
class ComputeUsageSettlement:
    """
    Attributes:
        id (str):
        hours (int):
        net_minor (int):
        tax_minor (int):
        total_minor (int):
        currency (str):
        outcome (ComputeUsageSettlementOutcome): `paid` — a taxed order paid in full from the balance.
            `insufficient_funds` — nothing was taken and the machine is held. `untaxed` — tax could not be computed, so no
            order exists and nothing was taken.
        created_at (datetime.datetime):
    """

    id: str
    hours: int
    net_minor: int
    tax_minor: int
    total_minor: int
    currency: str
    outcome: ComputeUsageSettlementOutcome
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        hours = self.hours

        net_minor = self.net_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        currency = self.currency

        outcome = self.outcome.value

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "hours": hours,
                "net_minor": net_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "currency": currency,
                "outcome": outcome,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        hours = d.pop("hours")

        net_minor = d.pop("net_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        outcome = ComputeUsageSettlementOutcome(d.pop("outcome"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        compute_usage_settlement = cls(
            id=id,
            hours=hours,
            net_minor=net_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            currency=currency,
            outcome=outcome,
            created_at=created_at,
        )

        return compute_usage_settlement
