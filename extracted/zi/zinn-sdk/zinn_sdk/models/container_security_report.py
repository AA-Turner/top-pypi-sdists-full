from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_security_report_answer import ContainerSecurityReportAnswer
from ..models.container_security_report_checked_item import ContainerSecurityReportCheckedItem
from ..models.container_security_report_worst import ContainerSecurityReportWorst
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_security_report_findings_item import ContainerSecurityReportFindingsItem


T = TypeVar("T", bound="ContainerSecurityReport")


@_attrs_define
class ContainerSecurityReport:
    """
    Attributes:
        scanned (bool): False until a scan of the app exists.
        pending (bool): A scan is queued or running now.
        release (int | None | Unset): The release that was live when scanned.
        scanned_at (datetime.datetime | Unset):
        reached (bool | Unset): False when the app could not be reached; never read as clean.
        worst (ContainerSecurityReportWorst | Unset):
        answer (ContainerSecurityReportAnswer | Unset): Why the live home page answers an error (the same cause the
            owner is e-mailed): `websocket_only` when it accepts a WebSocket upgrade, `not_answering` otherwise, empty when
            the home page answers normally or the app could not be reached.
        answer_status (int | None | Unset): The HTTP status the home page answered when `answer` is set.
        checked (list[ContainerSecurityReportCheckedItem] | Unset):
        findings (list[ContainerSecurityReportFindingsItem] | Unset):
    """

    scanned: bool
    pending: bool
    release: int | None | Unset = UNSET
    scanned_at: datetime.datetime | Unset = UNSET
    reached: bool | Unset = UNSET
    worst: ContainerSecurityReportWorst | Unset = UNSET
    answer: ContainerSecurityReportAnswer | Unset = UNSET
    answer_status: int | None | Unset = UNSET
    checked: list[ContainerSecurityReportCheckedItem] | Unset = UNSET
    findings: list[ContainerSecurityReportFindingsItem] | Unset = UNSET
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

        worst: str | Unset = UNSET
        if not isinstance(self.worst, Unset):
            worst = self.worst.value

        answer: str | Unset = UNSET
        if not isinstance(self.answer, Unset):
            answer = self.answer.value

        answer_status: int | None | Unset
        if isinstance(self.answer_status, Unset):
            answer_status = UNSET
        else:
            answer_status = self.answer_status

        checked: list[str] | Unset = UNSET
        if not isinstance(self.checked, Unset):
            checked = []
            for checked_item_data in self.checked:
                checked_item = checked_item_data.value
                checked.append(checked_item)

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
        if worst is not UNSET:
            field_dict["worst"] = worst
        if answer is not UNSET:
            field_dict["answer"] = answer
        if answer_status is not UNSET:
            field_dict["answer_status"] = answer_status
        if checked is not UNSET:
            field_dict["checked"] = checked
        if findings is not UNSET:
            field_dict["findings"] = findings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_security_report_findings_item import ContainerSecurityReportFindingsItem  # noqa: PLC0415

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

        _worst = d.pop("worst", UNSET)
        worst: ContainerSecurityReportWorst | Unset
        if isinstance(_worst, Unset):
            worst = UNSET
        else:
            worst = ContainerSecurityReportWorst(_worst)

        _answer = d.pop("answer", UNSET)
        answer: ContainerSecurityReportAnswer | Unset
        if isinstance(_answer, Unset):
            answer = UNSET
        else:
            answer = ContainerSecurityReportAnswer(_answer)

        def _parse_answer_status(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        answer_status = _parse_answer_status(d.pop("answer_status", UNSET))

        _checked = d.pop("checked", UNSET)
        checked: list[ContainerSecurityReportCheckedItem] | Unset = UNSET
        if _checked is not UNSET:
            checked = []
            for checked_item_data in _checked:
                checked_item = ContainerSecurityReportCheckedItem(checked_item_data)

                checked.append(checked_item)

        _findings = d.pop("findings", UNSET)
        findings: list[ContainerSecurityReportFindingsItem] | Unset = UNSET
        if _findings is not UNSET:
            findings = []
            for findings_item_data in _findings:
                findings_item = ContainerSecurityReportFindingsItem.from_dict(findings_item_data)

                findings.append(findings_item)

        container_security_report = cls(
            scanned=scanned,
            pending=pending,
            release=release,
            scanned_at=scanned_at,
            reached=reached,
            worst=worst,
            answer=answer,
            answer_status=answer_status,
            checked=checked,
            findings=findings,
        )

        container_security_report.additional_properties = d
        return container_security_report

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
