from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.acquisition_report_currency import AcquisitionReportCurrency
from ..models.acquisition_report_dimension import AcquisitionReportDimension
from ..models.acquisition_report_interval import AcquisitionReportInterval
from ..models.acquisition_report_touch import AcquisitionReportTouch

if TYPE_CHECKING:
    from ..models.acquisition_measures import AcquisitionMeasures
    from ..models.acquisition_report_excluded import AcquisitionReportExcluded
    from ..models.acquisition_report_recent_item import AcquisitionReportRecentItem
    from ..models.acquisition_report_rows_item import AcquisitionReportRowsItem
    from ..models.acquisition_report_series_item import AcquisitionReportSeriesItem


T = TypeVar("T", bound="AcquisitionReport")


@_attrs_define
class AcquisitionReport:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        dimension (AcquisitionReportDimension):
        touch (AcquisitionReportTouch):
        interval (AcquisitionReportInterval):
        currency (AcquisitionReportCurrency):
        include_tests (bool):
        excluded (AcquisitionReportExcluded): Sign-ups and paid invoices of our own and test organisations that the
            figures leave out (zero when `include_tests`).
        totals (AcquisitionMeasures):
        rows (list[AcquisitionReportRowsItem]):
        series (list[AcquisitionReportSeriesItem]):
        recent (list[AcquisitionReportRecentItem]):
    """

    since: datetime.date
    until: datetime.date
    dimension: AcquisitionReportDimension
    touch: AcquisitionReportTouch
    interval: AcquisitionReportInterval
    currency: AcquisitionReportCurrency
    include_tests: bool
    excluded: AcquisitionReportExcluded
    totals: AcquisitionMeasures
    rows: list[AcquisitionReportRowsItem]
    series: list[AcquisitionReportSeriesItem]
    recent: list[AcquisitionReportRecentItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        dimension = self.dimension.value

        touch = self.touch.value

        interval = self.interval.value

        currency = self.currency.value

        include_tests = self.include_tests

        excluded = self.excluded.to_dict()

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "until": until,
                "dimension": dimension,
                "touch": touch,
                "interval": interval,
                "currency": currency,
                "include_tests": include_tests,
                "excluded": excluded,
                "totals": totals,
                "rows": rows,
                "series": series,
                "recent": recent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.acquisition_measures import AcquisitionMeasures  # noqa: PLC0415
        from ..models.acquisition_report_excluded import AcquisitionReportExcluded  # noqa: PLC0415
        from ..models.acquisition_report_recent_item import AcquisitionReportRecentItem  # noqa: PLC0415
        from ..models.acquisition_report_rows_item import AcquisitionReportRowsItem  # noqa: PLC0415
        from ..models.acquisition_report_series_item import AcquisitionReportSeriesItem  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        dimension = AcquisitionReportDimension(d.pop("dimension"))

        touch = AcquisitionReportTouch(d.pop("touch"))

        interval = AcquisitionReportInterval(d.pop("interval"))

        currency = AcquisitionReportCurrency(d.pop("currency"))

        include_tests = d.pop("include_tests")

        excluded = AcquisitionReportExcluded.from_dict(d.pop("excluded"))

        totals = AcquisitionMeasures.from_dict(d.pop("totals"))

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AcquisitionReportRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = AcquisitionReportSeriesItem.from_dict(series_item_data)

            series.append(series_item)

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = AcquisitionReportRecentItem.from_dict(recent_item_data)

            recent.append(recent_item)

        acquisition_report = cls(
            since=since,
            until=until,
            dimension=dimension,
            touch=touch,
            interval=interval,
            currency=currency,
            include_tests=include_tests,
            excluded=excluded,
            totals=totals,
            rows=rows,
            series=series,
            recent=recent,
        )

        acquisition_report.additional_properties = d
        return acquisition_report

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
