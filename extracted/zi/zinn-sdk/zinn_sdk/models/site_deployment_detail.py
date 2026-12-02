from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.deploy_status import DeployStatus
from ..models.deploy_target import DeployTarget
from ..models.deploy_trigger import DeployTrigger

T = TypeVar("T", bound="SiteDeploymentDetail")


@_attrs_define
class SiteDeploymentDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        target (DeployTarget): Where the site is published from. `fleet` is our own managed fleet; the rest are managed
            edge hosts, deployed to from a pooled account of ours or the customer's own connected one. A machine identifier
            the client localises, never rendered raw.

            `vercel` is reachable **only** with a connected Vercel account: its free tier is licensed for non-commercial
            use, so a site is refused rather than hosted on ours.

            `plesk` is a **third kind of place**, and it is neither of the two above: the site is a Plesk *subscription* on
            a box reached through a connected control panel (`GET /v1/panels/connections`). It is not fleet-placed — there
            is no box of ours to allocate — and unlike every other off-fleet target **we are still the DNS authority** for
            it, because the panel is a machine we or the customer operate rather than a hosting vendor that runs its own
            nameservers. A `plesk` site is the one target that carries `panel_connection_id`, and it is required: the
            connection is the only thing that says *which* box the site lives on, so a `plesk` site without one is not
            degraded, it is unreachable.
        status (DeployStatus): `idle` means the site has never been deployed. It is reported, never stored — a stored
            idle would be a second way to say "no deployments" that could contradict the first.
        trigger (DeployTrigger): What caused the deploy. Stored because `requested_by` cannot answer it for a push — the
            actor there is a webhook delivery, not a person.
        repo (None | str):
        branch (None | str):
        commit (None | str):
        commit_message (None | str):
        live_url (None | str):
        message (None | str): Why it failed, else null. Rendered to the customer verbatim.
        requested_by (str):
        created_at (datetime.datetime):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        log (str): The build log, one timestamped line per step. Truncated from the FRONT when long — the end of a build
            log is where the failure is.
    """

    id: UUID
    site_id: UUID
    target: DeployTarget
    status: DeployStatus
    trigger: DeployTrigger
    repo: None | str
    branch: None | str
    commit: None | str
    commit_message: None | str
    live_url: None | str
    message: None | str
    requested_by: str
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    log: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        target = self.target.value

        status = self.status.value

        trigger = self.trigger.value

        repo: None | str
        repo = self.repo

        branch: None | str
        branch = self.branch

        commit: None | str
        commit = self.commit

        commit_message: None | str
        commit_message = self.commit_message

        live_url: None | str
        live_url = self.live_url

        message: None | str
        message = self.message

        requested_by = self.requested_by

        created_at = self.created_at.isoformat()

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        log = self.log

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "target": target,
                "status": status,
                "trigger": trigger,
                "repo": repo,
                "branch": branch,
                "commit": commit,
                "commit_message": commit_message,
                "live_url": live_url,
                "message": message,
                "requested_by": requested_by,
                "created_at": created_at,
                "started_at": started_at,
                "finished_at": finished_at,
                "log": log,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        target = DeployTarget(d.pop("target"))

        status = DeployStatus(d.pop("status"))

        trigger = DeployTrigger(d.pop("trigger"))

        def _parse_repo(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        repo = _parse_repo(d.pop("repo"))

        def _parse_branch(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        branch = _parse_branch(d.pop("branch"))

        def _parse_commit(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        commit = _parse_commit(d.pop("commit"))

        def _parse_commit_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        commit_message = _parse_commit_message(d.pop("commit_message"))

        def _parse_live_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        live_url = _parse_live_url(d.pop("live_url"))

        def _parse_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message = _parse_message(d.pop("message"))

        requested_by = d.pop("requested_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        log = d.pop("log")

        site_deployment_detail = cls(
            id=id,
            site_id=site_id,
            target=target,
            status=status,
            trigger=trigger,
            repo=repo,
            branch=branch,
            commit=commit,
            commit_message=commit_message,
            live_url=live_url,
            message=message,
            requested_by=requested_by,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
            log=log,
        )

        site_deployment_detail.additional_properties = d
        return site_deployment_detail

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
