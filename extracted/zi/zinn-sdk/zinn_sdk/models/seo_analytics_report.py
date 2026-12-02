from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_analytics_report_rows_item import SeoAnalyticsReportRowsItem


T = TypeVar("T", bound="SeoAnalyticsReport")


@_attrs_define
class SeoAnalyticsReport:
    """
    Attributes:
        property_ (str):
        rows (list[SeoAnalyticsReportRowsItem]):
        row_count (int):
        currency (str):
    """

    property_: str
    rows: list[SeoAnalyticsReportRowsItem]
    row_count: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        property_ = self.property_

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        row_count = self.row_count

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "property": property_,
                "rows": rows,
                "row_count": row_count,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_analytics_report_rows_item import SeoAnalyticsReportRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        property_ = d.pop("property")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = SeoAnalyticsReportRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        row_count = d.pop("row_count")

        currency = d.pop("currency")

        seo_analytics_report = cls(
            property_=property_,
            rows=rows,
            row_count=row_count,
            currency=currency,
        )

        seo_analytics_report.additional_properties = d
        return seo_analytics_report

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
