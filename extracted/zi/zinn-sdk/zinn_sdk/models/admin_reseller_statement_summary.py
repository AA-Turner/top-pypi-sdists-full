from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminResellerStatementSummary")


@_attrs_define
class AdminResellerStatementSummary:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (str):
        period_start (datetime.date):
        period_end (datetime.date):
        currency (str):
        subtotal_minor (int): The statement total in minor units. Named `subtotal_minor` because that is the model field
            — an earlier draft of this schema said `total_minor`, which exists nowhere, and mypy rather than any test is
            what caught it.
        unpriced_lines (int): Lines whose list price could not be resolved. Non-zero means the statement is provisional
            and not safe to bill from, which a staff member reading a reseller's latest statement needs to know.
    """

    id: UUID
    status: str
    period_start: datetime.date
    period_end: datetime.date
    currency: str
    subtotal_minor: int
    unpriced_lines: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        currency = self.currency

        subtotal_minor = self.subtotal_minor

        unpriced_lines = self.unpriced_lines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "period_start": period_start,
                "period_end": period_end,
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "unpriced_lines": unpriced_lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = d.pop("status")

        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        unpriced_lines = d.pop("unpriced_lines")

        admin_reseller_statement_summary = cls(
            id=id,
            status=status,
            period_start=period_start,
            period_end=period_end,
            currency=currency,
            subtotal_minor=subtotal_minor,
            unpriced_lines=unpriced_lines,
        )

        admin_reseller_statement_summary.additional_properties = d
        return admin_reseller_statement_summary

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
