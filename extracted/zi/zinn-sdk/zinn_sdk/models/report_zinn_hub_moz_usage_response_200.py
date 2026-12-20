from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.report_zinn_hub_moz_usage_response_200_project import ReportZinnHubMozUsageResponse200Project

T = TypeVar("T", bound="ReportZinnHubMozUsageResponse200")


@_attrs_define
class ReportZinnHubMozUsageResponse200:
    """
    Attributes:
        project (ReportZinnHubMozUsageResponse200Project):
        day (datetime.date):
        rows (int):
        reported_at (datetime.datetime):
    """

    project: ReportZinnHubMozUsageResponse200Project
    day: datetime.date
    rows: int
    reported_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        project = self.project.value

        day = self.day.isoformat()

        rows = self.rows

        reported_at = self.reported_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "project": project,
                "day": day,
                "rows": rows,
                "reported_at": reported_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project = ReportZinnHubMozUsageResponse200Project(d.pop("project"))

        day = datetime.date.fromisoformat(d.pop("day"))

        rows = d.pop("rows")

        reported_at = datetime.datetime.fromisoformat(d.pop("reported_at"))

        report_zinn_hub_moz_usage_response_200 = cls(
            project=project,
            day=day,
            rows=rows,
            reported_at=reported_at,
        )

        report_zinn_hub_moz_usage_response_200.additional_properties = d
        return report_zinn_hub_moz_usage_response_200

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
