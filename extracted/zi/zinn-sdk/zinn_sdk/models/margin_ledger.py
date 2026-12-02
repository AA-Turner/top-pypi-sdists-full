from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.margin_ledger_rows_item import MarginLedgerRowsItem


T = TypeVar("T", bound="MarginLedger")


@_attrs_define
class MarginLedger:
    """A period's revenue against Zinn®'s own cost (staff only,

    Attributes:
        period_start (datetime.date):
        period_end (datetime.date):
        currency (str):
        revenue_minor (int): ⛔ **Gross** — what was invoiced, before refunds. Pair it with `credit_minor`; reading it
            alone is the defect #2243 fixed, where a fully refunded sale still showed its full margin for ever.
        credit_minor (int): What was credited back in this period, as a **positive** number (#2243). A credit note
            carries the `supply_date` of the invoice it credits, so a refund always reopens the period of the sale rather
            than landing in the month it was processed.
        net_revenue_minor (int): `revenue_minor - credit_minor` — what the period actually kept, and the figure
            `margin_minor` is computed from.
        unattributed_credit_minor (int): The part of `credit_minor` that belongs to no catalogue row — a partial credit
            is one synthetic line raised against a whole invoice, so there is no plan to net it against. ⛔ **Excluded from
            `margin_minor`**, because it may be reversing revenue that total never counted (an uncosted plan); subtracting
            it anyway reported a loss on revenue the report had explicitly set aside. Stated here so the reader can see the
            size of what the margin figure could not account for.
        cost_minor (int): ⛔ Summed over the rows whose cost is **known**. Treating an unknown cost as zero here would
            inflate the margin by exactly the amount nobody has measured.
        margin_minor (int):
        coverage_bps (int): What share of the period's revenue has a known cost behind it, in basis points. A margin
            computed over 40% of the estate is a different number from one computed over all of it, and nothing else on the
            screen would say so.
        uncosted_subjects (int):
        uncosted_revenue_minor (int):
        rows (list[MarginLedgerRowsItem]):
    """

    period_start: datetime.date
    period_end: datetime.date
    currency: str
    revenue_minor: int
    credit_minor: int
    net_revenue_minor: int
    unattributed_credit_minor: int
    cost_minor: int
    margin_minor: int
    coverage_bps: int
    uncosted_subjects: int
    uncosted_revenue_minor: int
    rows: list[MarginLedgerRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        currency = self.currency

        revenue_minor = self.revenue_minor

        credit_minor = self.credit_minor

        net_revenue_minor = self.net_revenue_minor

        unattributed_credit_minor = self.unattributed_credit_minor

        cost_minor = self.cost_minor

        margin_minor = self.margin_minor

        coverage_bps = self.coverage_bps

        uncosted_subjects = self.uncosted_subjects

        uncosted_revenue_minor = self.uncosted_revenue_minor

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
                "currency": currency,
                "revenue_minor": revenue_minor,
                "credit_minor": credit_minor,
                "net_revenue_minor": net_revenue_minor,
                "unattributed_credit_minor": unattributed_credit_minor,
                "cost_minor": cost_minor,
                "margin_minor": margin_minor,
                "coverage_bps": coverage_bps,
                "uncosted_subjects": uncosted_subjects,
                "uncosted_revenue_minor": uncosted_revenue_minor,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.margin_ledger_rows_item import MarginLedgerRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        currency = d.pop("currency")

        revenue_minor = d.pop("revenue_minor")

        credit_minor = d.pop("credit_minor")

        net_revenue_minor = d.pop("net_revenue_minor")

        unattributed_credit_minor = d.pop("unattributed_credit_minor")

        cost_minor = d.pop("cost_minor")

        margin_minor = d.pop("margin_minor")

        coverage_bps = d.pop("coverage_bps")

        uncosted_subjects = d.pop("uncosted_subjects")

        uncosted_revenue_minor = d.pop("uncosted_revenue_minor")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = MarginLedgerRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        margin_ledger = cls(
            period_start=period_start,
            period_end=period_end,
            currency=currency,
            revenue_minor=revenue_minor,
            credit_minor=credit_minor,
            net_revenue_minor=net_revenue_minor,
            unattributed_credit_minor=unattributed_credit_minor,
            cost_minor=cost_minor,
            margin_minor=margin_minor,
            coverage_bps=coverage_bps,
            uncosted_subjects=uncosted_subjects,
            uncosted_revenue_minor=uncosted_revenue_minor,
            rows=rows,
        )

        margin_ledger.additional_properties = d
        return margin_ledger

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
