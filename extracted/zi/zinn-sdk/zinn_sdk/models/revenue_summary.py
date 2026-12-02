from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.revenue_summary_by_currency_item import RevenueSummaryByCurrencyItem
    from ..models.revenue_summary_by_month_item import RevenueSummaryByMonthItem


T = TypeVar("T", bound="RevenueSummary")


@_attrs_define
class RevenueSummary:
    """docs/34 §5.1. Recognised revenue for a period and the deferred balance at its close, under the owner's 2026-08-02
    ruling that a term paid up front is released monthly.

        Attributes:
            from_ (datetime.date): First day of the period, inclusive.
            to (datetime.date): Last day of the period, inclusive.
            recognised_usd_minor (int): Revenue **earned** in the period, USD minor units at each document's own captured FX
                rate. ⛔ Not what was invoiced in the period, and not what was collected.
            deferred_closing_usd_minor (int): Invoiced but not yet earned at the period's end — a balance-sheet liability.
                Counts every scheduled month after the period end, however far out.
            by_currency (list[RevenueSummaryByCurrencyItem]): Recognised revenue per currency, **untranslated**, for
                reconciling against a bank account denominated in that currency.
            by_month (list[RevenueSummaryByMonthItem]): The recognition curve — one entry per calendar month in the period.
            excluded_internal_usd_minor (int): Recognised revenue in the period belonging to our own internal/test
                organisations, left OUT of every figure above (owner ruling 2026-09-28). Reported so the exclusion is never
                silent; zero when nothing was withheld.
    """

    from_: datetime.date
    to: datetime.date
    recognised_usd_minor: int
    deferred_closing_usd_minor: int
    by_currency: list[RevenueSummaryByCurrencyItem]
    by_month: list[RevenueSummaryByMonthItem]
    excluded_internal_usd_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_.isoformat()

        to = self.to.isoformat()

        recognised_usd_minor = self.recognised_usd_minor

        deferred_closing_usd_minor = self.deferred_closing_usd_minor

        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        by_month = []
        for by_month_item_data in self.by_month:
            by_month_item = by_month_item_data.to_dict()
            by_month.append(by_month_item)

        excluded_internal_usd_minor = self.excluded_internal_usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from": from_,
                "to": to,
                "recognised_usd_minor": recognised_usd_minor,
                "deferred_closing_usd_minor": deferred_closing_usd_minor,
                "by_currency": by_currency,
                "by_month": by_month,
                "excluded_internal_usd_minor": excluded_internal_usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.revenue_summary_by_currency_item import RevenueSummaryByCurrencyItem  # noqa: PLC0415
        from ..models.revenue_summary_by_month_item import RevenueSummaryByMonthItem  # noqa: PLC0415

        d = dict(src_dict)
        from_ = datetime.date.fromisoformat(d.pop("from"))

        to = datetime.date.fromisoformat(d.pop("to"))

        recognised_usd_minor = d.pop("recognised_usd_minor")

        deferred_closing_usd_minor = d.pop("deferred_closing_usd_minor")

        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = RevenueSummaryByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        by_month = []
        _by_month = d.pop("by_month")
        for by_month_item_data in _by_month:
            by_month_item = RevenueSummaryByMonthItem.from_dict(by_month_item_data)

            by_month.append(by_month_item)

        excluded_internal_usd_minor = d.pop("excluded_internal_usd_minor")

        revenue_summary = cls(
            from_=from_,
            to=to,
            recognised_usd_minor=recognised_usd_minor,
            deferred_closing_usd_minor=deferred_closing_usd_minor,
            by_currency=by_currency,
            by_month=by_month,
            excluded_internal_usd_minor=excluded_internal_usd_minor,
        )

        revenue_summary.additional_properties = d
        return revenue_summary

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
