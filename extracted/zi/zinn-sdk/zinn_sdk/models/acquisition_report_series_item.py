from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AcquisitionReportSeriesItem")


@_attrs_define
class AcquisitionReportSeriesItem:
    """
    Attributes:
        period (datetime.date):
        key (str):
        signups (int):
        revenue_usd_minor (int):
    """

    period: datetime.date
    key: str
    signups: int
    revenue_usd_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period = self.period.isoformat()

        key = self.key

        signups = self.signups

        revenue_usd_minor = self.revenue_usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period": period,
                "key": key,
                "signups": signups,
                "revenue_usd_minor": revenue_usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period = datetime.date.fromisoformat(d.pop("period"))

        key = d.pop("key")

        signups = d.pop("signups")

        revenue_usd_minor = d.pop("revenue_usd_minor")

        acquisition_report_series_item = cls(
            period=period,
            key=key,
            signups=signups,
            revenue_usd_minor=revenue_usd_minor,
        )

        acquisition_report_series_item.additional_properties = d
        return acquisition_report_series_item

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
