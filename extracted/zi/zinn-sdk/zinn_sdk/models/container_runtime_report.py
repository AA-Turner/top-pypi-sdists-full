from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_runtime_report_worst import ContainerRuntimeReportWorst
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_error_finding import ContainerErrorFinding


T = TypeVar("T", bound="ContainerRuntimeReport")


@_attrs_define
class ContainerRuntimeReport:
    """
    Attributes:
        scanned (bool): False until a scan of the app exists.
        pending (bool): A scan is queued or running now.
        release (int | None | Unset): The release that was live when read.
        scanned_at (datetime.datetime | Unset):
        reached (bool | Unset): False when the app's output could not be read; never read as clean.
        edge (bool | Unset): False when our edge counters could not be read.
        requests_24h (int | Unset):
        errors_24h (int | Unset): 5xx answers in the last 24 h.
        worst (ContainerRuntimeReportWorst | Unset):
        findings (list[ContainerErrorFinding] | Unset):
    """

    scanned: bool
    pending: bool
    release: int | None | Unset = UNSET
    scanned_at: datetime.datetime | Unset = UNSET
    reached: bool | Unset = UNSET
    edge: bool | Unset = UNSET
    requests_24h: int | Unset = UNSET
    errors_24h: int | Unset = UNSET
    worst: ContainerRuntimeReportWorst | Unset = UNSET
    findings: list[ContainerErrorFinding] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scanned = self.scanned

        pending = self.pending

        release: int | None | Unset
        if isinstance(self.release, Unset):
            release = UNSET
        else:
            release = self.release

        scanned_at: str | Unset = UNSET
        if not isinstance(self.scanned_at, Unset):
            scanned_at = self.scanned_at.isoformat()

        reached = self.reached

        edge = self.edge

        requests_24h = self.requests_24h

        errors_24h = self.errors_24h

        worst: str | Unset = UNSET
        if not isinstance(self.worst, Unset):
            worst = self.worst.value

        findings: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.findings, Unset):
            findings = []
            for findings_item_data in self.findings:
                findings_item = findings_item_data.to_dict()
                findings.append(findings_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scanned": scanned,
                "pending": pending,
            }
        )
        if release is not UNSET:
            field_dict["release"] = release
        if scanned_at is not UNSET:
            field_dict["scanned_at"] = scanned_at
        if reached is not UNSET:
            field_dict["reached"] = reached
        if edge is not UNSET:
            field_dict["edge"] = edge
        if requests_24h is not UNSET:
            field_dict["requests_24h"] = requests_24h
        if errors_24h is not UNSET:
            field_dict["errors_24h"] = errors_24h
        if worst is not UNSET:
            field_dict["worst"] = worst
        if findings is not UNSET:
            field_dict["findings"] = findings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_error_finding import ContainerErrorFinding  # noqa: PLC0415

        d = dict(src_dict)
        scanned = d.pop("scanned")

        pending = d.pop("pending")

        def _parse_release(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        release = _parse_release(d.pop("release", UNSET))

        _scanned_at = d.pop("scanned_at", UNSET)
        scanned_at: datetime.datetime | Unset
        if isinstance(_scanned_at, Unset):
            scanned_at = UNSET
        else:
            scanned_at = datetime.datetime.fromisoformat(_scanned_at)

        reached = d.pop("reached", UNSET)

        edge = d.pop("edge", UNSET)

        requests_24h = d.pop("requests_24h", UNSET)

        errors_24h = d.pop("errors_24h", UNSET)

        _worst = d.pop("worst", UNSET)
        worst: ContainerRuntimeReportWorst | Unset
        if isinstance(_worst, Unset):
            worst = UNSET
        else:
            worst = ContainerRuntimeReportWorst(_worst)

        _findings = d.pop("findings", UNSET)
        findings: list[ContainerErrorFinding] | Unset = UNSET
        if _findings is not UNSET:
            findings = []
            for findings_item_data in _findings:
                findings_item = ContainerErrorFinding.from_dict(findings_item_data)

                findings.append(findings_item)

        container_runtime_report = cls(
            scanned=scanned,
            pending=pending,
            release=release,
            scanned_at=scanned_at,
            reached=reached,
            edge=edge,
            requests_24h=requests_24h,
            errors_24h=errors_24h,
            worst=worst,
            findings=findings,
        )

        container_runtime_report.additional_properties = d
        return container_runtime_report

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
