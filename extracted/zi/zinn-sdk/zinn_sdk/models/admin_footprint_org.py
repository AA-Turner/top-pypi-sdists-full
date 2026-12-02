from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_footprint_org_findings_item import AdminFootprintOrgFindingsItem
    from ..models.admin_footprint_run import AdminFootprintRun


T = TypeVar("T", bound="AdminFootprintOrg")


@_attrs_define
class AdminFootprintOrg:
    """
    Attributes:
        org_id (UUID):
        org_name (str):
        enabled (bool):
        cadence_days (int):
        external_allowance (int):
        external_used (int):
        checks_allowance (int):
        checks_used (int):
        hosted_count (int):
        external_sites (list[str]):
        runs (list[AdminFootprintRun]):
        findings (list[AdminFootprintOrgFindingsItem]): The latest finished check's findings, as the customer sees them.
        external_remaining (int | None | Unset):
        latest (AdminFootprintRun | None | Unset):
    """

    org_id: UUID
    org_name: str
    enabled: bool
    cadence_days: int
    external_allowance: int
    external_used: int
    checks_allowance: int
    checks_used: int
    hosted_count: int
    external_sites: list[str]
    runs: list[AdminFootprintRun]
    findings: list[AdminFootprintOrgFindingsItem]
    external_remaining: int | None | Unset = UNSET
    latest: AdminFootprintRun | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_footprint_run import AdminFootprintRun  # noqa: PLC0415

        org_id = str(self.org_id)

        org_name = self.org_name

        enabled = self.enabled

        cadence_days = self.cadence_days

        external_allowance = self.external_allowance

        external_used = self.external_used

        checks_allowance = self.checks_allowance

        checks_used = self.checks_used

        hosted_count = self.hosted_count

        external_sites = self.external_sites

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        external_remaining: int | None | Unset
        if isinstance(self.external_remaining, Unset):
            external_remaining = UNSET
        else:
            external_remaining = self.external_remaining

        latest: dict[str, Any] | None | Unset
        if isinstance(self.latest, Unset):
            latest = UNSET
        elif isinstance(self.latest, AdminFootprintRun):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "enabled": enabled,
                "cadence_days": cadence_days,
                "external_allowance": external_allowance,
                "external_used": external_used,
                "checks_allowance": checks_allowance,
                "checks_used": checks_used,
                "hosted_count": hosted_count,
                "external_sites": external_sites,
                "runs": runs,
                "findings": findings,
            }
        )
        if external_remaining is not UNSET:
            field_dict["external_remaining"] = external_remaining
        if latest is not UNSET:
            field_dict["latest"] = latest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_footprint_org_findings_item import AdminFootprintOrgFindingsItem  # noqa: PLC0415
        from ..models.admin_footprint_run import AdminFootprintRun  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        enabled = d.pop("enabled")

        cadence_days = d.pop("cadence_days")

        external_allowance = d.pop("external_allowance")

        external_used = d.pop("external_used")

        checks_allowance = d.pop("checks_allowance")

        checks_used = d.pop("checks_used")

        hosted_count = d.pop("hosted_count")

        external_sites = cast(list[str], d.pop("external_sites"))

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = AdminFootprintRun.from_dict(runs_item_data)

            runs.append(runs_item)

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = AdminFootprintOrgFindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        def _parse_external_remaining(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        external_remaining = _parse_external_remaining(d.pop("external_remaining", UNSET))

        def _parse_latest(data: object) -> AdminFootprintRun | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = AdminFootprintRun.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminFootprintRun | None | Unset, data)

        latest = _parse_latest(d.pop("latest", UNSET))

        admin_footprint_org = cls(
            org_id=org_id,
            org_name=org_name,
            enabled=enabled,
            cadence_days=cadence_days,
            external_allowance=external_allowance,
            external_used=external_used,
            checks_allowance=checks_allowance,
            checks_used=checks_used,
            hosted_count=hosted_count,
            external_sites=external_sites,
            runs=runs,
            findings=findings,
            external_remaining=external_remaining,
            latest=latest,
        )

        admin_footprint_org.additional_properties = d
        return admin_footprint_org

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
