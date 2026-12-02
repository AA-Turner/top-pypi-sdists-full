from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversions_report_currency import ConversionsReportCurrency
from ..models.conversions_report_dimension import ConversionsReportDimension
from ..models.conversions_report_interval import ConversionsReportInterval

if TYPE_CHECKING:
    from ..models.conversions_counts import ConversionsCounts
    from ..models.conversions_report_products_item import ConversionsReportProductsItem
    from ..models.conversions_report_recent_item import ConversionsReportRecentItem
    from ..models.conversions_report_rows_item import ConversionsReportRowsItem
    from ..models.conversions_report_series_item import ConversionsReportSeriesItem


T = TypeVar("T", bound="ConversionsReport")


@_attrs_define
class ConversionsReport:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        dimension (ConversionsReportDimension):
        interval (ConversionsReportInterval):
        include_tests (bool):
        currency (ConversionsReportCurrency):
        totals (ConversionsCounts):
        rows (list[ConversionsReportRowsItem]): Every key in the window — never truncated.
        series (list[ConversionsReportSeriesItem]): Per period, the six busiest keys; the rest folded into `(other)`.
        recent (list[ConversionsReportRecentItem]):
        products (list[ConversionsReportProductsItem]):
    """

    since: datetime.date
    until: datetime.date
    dimension: ConversionsReportDimension
    interval: ConversionsReportInterval
    include_tests: bool
    currency: ConversionsReportCurrency
    totals: ConversionsCounts
    rows: list[ConversionsReportRowsItem]
    series: list[ConversionsReportSeriesItem]
    recent: list[ConversionsReportRecentItem]
    products: list[ConversionsReportProductsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        dimension = self.dimension.value

        interval = self.interval.value

        include_tests = self.include_tests

        currency = self.currency.value

        totals = self.totals.to_dict()

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        series = []
        for series_item_data in self.series:
            series_item = series_item_data.to_dict()
            series.append(series_item)

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "until": until,
                "dimension": dimension,
                "interval": interval,
                "include_tests": include_tests,
                "currency": currency,
                "totals": totals,
                "rows": rows,
                "series": series,
                "recent": recent,
                "products": products,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.conversions_counts import ConversionsCounts  # noqa: PLC0415
        from ..models.conversions_report_products_item import ConversionsReportProductsItem  # noqa: PLC0415
        from ..models.conversions_report_recent_item import ConversionsReportRecentItem  # noqa: PLC0415
        from ..models.conversions_report_rows_item import ConversionsReportRowsItem  # noqa: PLC0415
        from ..models.conversions_report_series_item import ConversionsReportSeriesItem  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        dimension = ConversionsReportDimension(d.pop("dimension"))

        interval = ConversionsReportInterval(d.pop("interval"))

        include_tests = d.pop("include_tests")

        currency = ConversionsReportCurrency(d.pop("currency"))

        totals = ConversionsCounts.from_dict(d.pop("totals"))

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = ConversionsReportRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = ConversionsReportSeriesItem.from_dict(series_item_data)

            series.append(series_item)

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = ConversionsReportRecentItem.from_dict(recent_item_data)

            recent.append(recent_item)

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = ConversionsReportProductsItem.from_dict(products_item_data)

            products.append(products_item)

        conversions_report = cls(
            since=since,
            until=until,
            dimension=dimension,
            interval=interval,
            include_tests=include_tests,
            currency=currency,
            totals=totals,
            rows=rows,
            series=series,
            recent=recent,
            products=products,
        )

        conversions_report.additional_properties = d
        return conversions_report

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
