from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.worker_host_report import WorkerHostReport


T = TypeVar("T", bound="WorkerHeartbeatRequest")


@_attrs_define
class WorkerHeartbeatRequest:
    """
    Attributes:
        instance_id (str):
        agent_version (str | Unset):
        report (WorkerHostReport | Unset): One heartbeat's observed host state.
        claim_commands (bool | Unset): False for a probe that reads the host's identity and discards the response (the
            converge's verify step). It claims no commands, so none is lost to a caller that will never run it. Default:
            True.
    """

    instance_id: str
    agent_version: str | Unset = UNSET
    report: WorkerHostReport | Unset = UNSET
    claim_commands: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        instance_id = self.instance_id

        agent_version = self.agent_version

        report: dict[str, Any] | Unset = UNSET
        if not isinstance(self.report, Unset):
            report = self.report.to_dict()

        claim_commands = self.claim_commands

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "instance_id": instance_id,
            }
        )
        if agent_version is not UNSET:
            field_dict["agent_version"] = agent_version
        if report is not UNSET:
            field_dict["report"] = report
        if claim_commands is not UNSET:
            field_dict["claim_commands"] = claim_commands

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.worker_host_report import WorkerHostReport  # noqa: PLC0415

        d = dict(src_dict)
        instance_id = d.pop("instance_id")

        agent_version = d.pop("agent_version", UNSET)

        _report = d.pop("report", UNSET)
        report: WorkerHostReport | Unset
        if isinstance(_report, Unset):
            report = UNSET
        else:
            report = WorkerHostReport.from_dict(_report)

        claim_commands = d.pop("claim_commands", UNSET)

        worker_heartbeat_request = cls(
            instance_id=instance_id,
            agent_version=agent_version,
            report=report,
            claim_commands=claim_commands,
        )

        worker_heartbeat_request.additional_properties = d
        return worker_heartbeat_request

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
