from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_footprint_overview_stats_30d_findings_by_severity import (
        AdminFootprintOverviewStats30DFindingsBySeverity,
    )
    from ..models.admin_footprint_overview_stats_30d_top_findings_item import (
        AdminFootprintOverviewStats30DTopFindingsItem,
    )


T = TypeVar("T", bound="AdminFootprintOverviewStats30D")


@_attrs_define
class AdminFootprintOverviewStats30D:
    """What the checker did in thirty days. Computed at most every ten minutes.

    Attributes:
        checks (int): Customer checks started in thirty days.
        failed_7d (int): Checks that failed in seven days.
        external_sites (int): Sites hosted elsewhere that customers have added.
        findings_by_severity (AdminFootprintOverviewStats30DFindingsBySeverity):
        top_findings (list[AdminFootprintOverviewStats30DTopFindingsItem]): The most common findings, at most 25.
        computed_at (datetime.datetime):
    """

    checks: int
    failed_7d: int
    external_sites: int
    findings_by_severity: AdminFootprintOverviewStats30DFindingsBySeverity
    top_findings: list[AdminFootprintOverviewStats30DTopFindingsItem]
    computed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checks = self.checks

        failed_7d = self.failed_7d

        external_sites = self.external_sites

        findings_by_severity = self.findings_by_severity.to_dict()

        top_findings = []
        for top_findings_item_data in self.top_findings:
            top_findings_item = top_findings_item_data.to_dict()
            top_findings.append(top_findings_item)

        computed_at = self.computed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checks": checks,
                "failed_7d": failed_7d,
                "external_sites": external_sites,
                "findings_by_severity": findings_by_severity,
                "top_findings": top_findings,
                "computed_at": computed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_footprint_overview_stats_30d_findings_by_severity import (
            AdminFootprintOverviewStats30DFindingsBySeverity,  # noqa: PLC0415
        )
        from ..models.admin_footprint_overview_stats_30d_top_findings_item import (
            AdminFootprintOverviewStats30DTopFindingsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        checks = d.pop("checks")

        failed_7d = d.pop("failed_7d")

        external_sites = d.pop("external_sites")

        findings_by_severity = AdminFootprintOverviewStats30DFindingsBySeverity.from_dict(d.pop("findings_by_severity"))

        top_findings = []
        _top_findings = d.pop("top_findings")
        for top_findings_item_data in _top_findings:
            top_findings_item = AdminFootprintOverviewStats30DTopFindingsItem.from_dict(top_findings_item_data)

            top_findings.append(top_findings_item)

        computed_at = datetime.datetime.fromisoformat(d.pop("computed_at"))

        admin_footprint_overview_stats_30d = cls(
            checks=checks,
            failed_7d=failed_7d,
            external_sites=external_sites,
            findings_by_severity=findings_by_severity,
            top_findings=top_findings,
            computed_at=computed_at,
        )

        admin_footprint_overview_stats_30d.additional_properties = d
        return admin_footprint_overview_stats_30d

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
