from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_code_report_source import ContainerCodeReportSource
from ..models.container_code_report_worst import ContainerCodeReportWorst
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_error_finding import ContainerErrorFinding


T = TypeVar("T", bound="ContainerCodeReport")


@_attrs_define
class ContainerCodeReport:
    """
    Attributes:
        scanned (bool): False when there is no build log to read.
        source (ContainerCodeReportSource): `image`: the live release is a ready-made image, no build of ours. `none`:
            nothing has been built or released yet.
        build (int | None | Unset): The build number that was read.
        building (bool | Unset): True while the app's FIRST build is still queued or running: its log is empty because
            the build has not finished, so it is neither clean nor unreadable.
        worst (ContainerCodeReportWorst | Unset):
        findings (list[ContainerErrorFinding] | Unset):
    """

    scanned: bool
    source: ContainerCodeReportSource
    build: int | None | Unset = UNSET
    building: bool | Unset = UNSET
    worst: ContainerCodeReportWorst | Unset = UNSET
    findings: list[ContainerErrorFinding] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scanned = self.scanned

        source = self.source.value

        build: int | None | Unset
        if isinstance(self.build, Unset):
            build = UNSET
        else:
            build = self.build

        building = self.building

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
                "source": source,
            }
        )
        if build is not UNSET:
            field_dict["build"] = build
        if building is not UNSET:
            field_dict["building"] = building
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

        source = ContainerCodeReportSource(d.pop("source"))

        def _parse_build(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        build = _parse_build(d.pop("build", UNSET))

        building = d.pop("building", UNSET)

        _worst = d.pop("worst", UNSET)
        worst: ContainerCodeReportWorst | Unset
        if isinstance(_worst, Unset):
            worst = UNSET
        else:
            worst = ContainerCodeReportWorst(_worst)

        _findings = d.pop("findings", UNSET)
        findings: list[ContainerErrorFinding] | Unset = UNSET
        if _findings is not UNSET:
            findings = []
            for findings_item_data in _findings:
                findings_item = ContainerErrorFinding.from_dict(findings_item_data)

                findings.append(findings_item)

        container_code_report = cls(
            scanned=scanned,
            source=source,
            build=build,
            building=building,
            worst=worst,
            findings=findings,
        )

        container_code_report.additional_properties = d
        return container_code_report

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
