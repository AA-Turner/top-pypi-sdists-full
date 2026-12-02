from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sla_credit_outcome import SlaCreditOutcome

T = TypeVar("T", bound="SlaCredit")


@_attrs_define
class SlaCredit:
    """
    Attributes:
        id (UUID):
        period_start (datetime.datetime):
        credit_percent (int):
        amount_minor (int): The credit in integer minor units of `currency` (§2.8 — money is never a float).
        currency (str):
        outcome (SlaCreditOutcome): Whether the month adjudicated, or the credit was granted because our coverage could
            not decide it.
        uptime_percent (str):
        created_at (datetime.datetime):
    """

    id: UUID
    period_start: datetime.datetime
    credit_percent: int
    amount_minor: int
    currency: str
    outcome: SlaCreditOutcome
    uptime_percent: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        period_start = self.period_start.isoformat()

        credit_percent = self.credit_percent

        amount_minor = self.amount_minor

        currency = self.currency

        outcome = self.outcome.value

        uptime_percent = self.uptime_percent

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "period_start": period_start,
                "credit_percent": credit_percent,
                "amount_minor": amount_minor,
                "currency": currency,
                "outcome": outcome,
                "uptime_percent": uptime_percent,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        period_start = datetime.datetime.fromisoformat(d.pop("period_start"))

        credit_percent = d.pop("credit_percent")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        outcome = SlaCreditOutcome(d.pop("outcome"))

        uptime_percent = d.pop("uptime_percent")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        sla_credit = cls(
            id=id,
            period_start=period_start,
            credit_percent=credit_percent,
            amount_minor=amount_minor,
            currency=currency,
            outcome=outcome,
            uptime_percent=uptime_percent,
            created_at=created_at,
        )

        sla_credit.additional_properties = d
        return sla_credit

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
