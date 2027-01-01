from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_run_kind import CampaignRunKind
from ..models.campaign_run_status import CampaignRunStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_run_result import CampaignRunResult


T = TypeVar("T", bound="CampaignRun")


@_attrs_define
class CampaignRun:
    """A Pulumi run of a campaign's program (its folder's project, stack
    `campaign`) in its org's sandbox: a preview, whose plan is kept for a
    deploy; a deploy, which applies a preview's plan and stores the state it
    leaves; a refresh, which shows what moved on the platforms since the
    state and writes nothing; or an adoption, which takes a refresh's drift
    into the state. A program that fails is a run too, `failed`, its reasons
    in `log` and `result`.

        Attributes:
            id (str): A run's ID: `run_` and a UUIDv7.
            kind (CampaignRunKind):
            status (CampaignRunStatus):
            state_version (int): The campaign's state version it started from: 0 before its first deploy.
            exit_code (int | None): The command's exit code: `null` while running, or when it was killed.
            timed_out (bool):
            log (str): What the run did, for people: each resource Pulumi changes, its errors, and
                what the command wrote on stderr.
            created_by (str): Who started it: the session's subject.
            created_at (datetime.datetime):
            preview (str | Unset): A run's ID: `run_` and a UUIDv7.
            refresh (str | Unset): A run's ID: `run_` and a UUIDv7.
            result (CampaignRunResult | Unset): Pulumi's answer: a preview's JSON (`pulumi preview --json`: its `steps`,
                `changeSummary` and `diagnostics`); a refresh's `summary` (Pulumi's
                summary event) and `changes`, each resource that moved on the platforms
                (`op`, `urn`, `type`, and its outputs, `old` in the state and `new` as
                read); or a deploy's or an adoption's `summary` and the stack's
                `outputs`. Absent when it printed none. A refresh that found drift
                succeeds with exit code 7, one that found none with 0.
            finished_at (datetime.datetime | Unset):
    """

    id: str
    kind: CampaignRunKind
    status: CampaignRunStatus
    state_version: int
    exit_code: int | None
    timed_out: bool
    log: str
    created_by: str
    created_at: datetime.datetime
    preview: str | Unset = UNSET
    refresh: str | Unset = UNSET
    result: CampaignRunResult | Unset = UNSET
    finished_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.campaign_run_result import CampaignRunResult  # noqa: PLC0415

        id = self.id

        kind = self.kind.value

        status = self.status.value

        state_version = self.state_version

        exit_code: int | None
        exit_code = self.exit_code

        timed_out = self.timed_out

        log = self.log

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        preview = self.preview

        refresh = self.refresh

        result: dict[str, Any] | Unset = UNSET
        if not isinstance(self.result, Unset):
            result = self.result.to_dict()

        finished_at: str | Unset = UNSET
        if not isinstance(self.finished_at, Unset):
            finished_at = self.finished_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "status": status,
                "stateVersion": state_version,
                "exitCode": exit_code,
                "timedOut": timed_out,
                "log": log,
                "createdBy": created_by,
                "createdAt": created_at,
            }
        )
        if preview is not UNSET:
            field_dict["preview"] = preview
        if refresh is not UNSET:
            field_dict["refresh"] = refresh
        if result is not UNSET:
            field_dict["result"] = result
        if finished_at is not UNSET:
            field_dict["finishedAt"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_run_result import CampaignRunResult  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        kind = CampaignRunKind(d.pop("kind"))

        status = CampaignRunStatus(d.pop("status"))

        state_version = d.pop("stateVersion")

        def _parse_exit_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        exit_code = _parse_exit_code(d.pop("exitCode"))

        timed_out = d.pop("timedOut")

        log = d.pop("log")

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        preview = d.pop("preview", UNSET)

        refresh = d.pop("refresh", UNSET)

        _result = d.pop("result", UNSET)
        result: CampaignRunResult | Unset
        if isinstance(_result, Unset):
            result = UNSET
        else:
            result = CampaignRunResult.from_dict(_result)

        _finished_at = d.pop("finishedAt", UNSET)
        finished_at: datetime.datetime | Unset
        if isinstance(_finished_at, Unset):
            finished_at = UNSET
        else:
            finished_at = datetime.datetime.fromisoformat(_finished_at)

        campaign_run = cls(
            id=id,
            kind=kind,
            status=status,
            state_version=state_version,
            exit_code=exit_code,
            timed_out=timed_out,
            log=log,
            created_by=created_by,
            created_at=created_at,
            preview=preview,
            refresh=refresh,
            result=result,
            finished_at=finished_at,
        )

        campaign_run.additional_properties = d
        return campaign_run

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
