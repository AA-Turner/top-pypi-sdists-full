from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ad_sources_report_currency import AdSourcesReportCurrency
from ..models.ad_sources_report_touch import AdSourcesReportTouch

if TYPE_CHECKING:
    from ..models.ad_sources_measures import AdSourcesMeasures
    from ..models.ad_sources_report_configured_item import AdSourcesReportConfiguredItem
    from ..models.ad_sources_row import AdSourcesRow
    from ..models.ad_sources_source import AdSourcesSource


T = TypeVar("T", bound="AdSourcesReport")


@_attrs_define
class AdSourcesReport:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        touch (AdSourcesReportTouch):
        currency (AdSourcesReportCurrency):
        include_tests (bool):
        mrr_month (datetime.date | None):
        unattributed_signups (int): Sign-ups in the window with no recorded touch at all.
        configured (list[AdSourcesReportConfiguredItem]):
        totals (AdSourcesMeasures):
        sources (list[AdSourcesSource]):
        rows (list[AdSourcesRow]):
    """

    since: datetime.date
    until: datetime.date
    touch: AdSourcesReportTouch
    currency: AdSourcesReportCurrency
    include_tests: bool
    mrr_month: datetime.date | None
    unattributed_signups: int
    configured: list[AdSourcesReportConfiguredItem]
    totals: AdSourcesMeasures
    sources: list[AdSourcesSource]
    rows: list[AdSourcesRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        touch = self.touch.value

        currency = self.currency.value

        include_tests = self.include_tests

        mrr_month: None | str
        if isinstance(self.mrr_month, datetime.date):
            mrr_month = self.mrr_month.isoformat()
        else:
            mrr_month = self.mrr_month

        unattributed_signups = self.unattributed_signups

        configured = []
        for configured_item_data in self.configured:
            configured_item = configured_item_data.to_dict()
            configured.append(configured_item)

        totals = self.totals.to_dict()

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "until": until,
                "touch": touch,
                "currency": currency,
                "include_tests": include_tests,
                "mrr_month": mrr_month,
                "unattributed_signups": unattributed_signups,
                "configured": configured,
                "totals": totals,
                "sources": sources,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ad_sources_measures import AdSourcesMeasures  # noqa: PLC0415
        from ..models.ad_sources_report_configured_item import AdSourcesReportConfiguredItem  # noqa: PLC0415
        from ..models.ad_sources_row import AdSourcesRow  # noqa: PLC0415
        from ..models.ad_sources_source import AdSourcesSource  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        touch = AdSourcesReportTouch(d.pop("touch"))

        currency = AdSourcesReportCurrency(d.pop("currency"))

        include_tests = d.pop("include_tests")

        def _parse_mrr_month(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mrr_month_type_0 = datetime.date.fromisoformat(data)

                return mrr_month_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        mrr_month = _parse_mrr_month(d.pop("mrr_month"))

        unattributed_signups = d.pop("unattributed_signups")

        configured = []
        _configured = d.pop("configured")
        for configured_item_data in _configured:
            configured_item = AdSourcesReportConfiguredItem.from_dict(configured_item_data)

            configured.append(configured_item)

        totals = AdSourcesMeasures.from_dict(d.pop("totals"))

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = AdSourcesSource.from_dict(sources_item_data)

            sources.append(sources_item)

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdSourcesRow.from_dict(rows_item_data)

            rows.append(rows_item)

        ad_sources_report = cls(
            since=since,
            until=until,
            touch=touch,
            currency=currency,
            include_tests=include_tests,
            mrr_month=mrr_month,
            unattributed_signups=unattributed_signups,
            configured=configured,
            totals=totals,
            sources=sources,
            rows=rows,
        )

        ad_sources_report.additional_properties = d
        return ad_sources_report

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
