from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provisioning_task_kind import ProvisioningTaskKind
from ..models.provisioning_task_status import ProvisioningTaskStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProvisioningTask")


@_attrs_define
class ProvisioningTask:
    """One provisioning run — a Temporal workflow execution joined to the site it is building and the account that owns it.

    Attributes:
        id (str): The Temporal workflow id, which for a provisioning run is `provision-site:{siteId}` — so it is also
            the link back to the site. It is NOT unique in this feed: every retry of one site's run reuses it. Example:
            provision-site:0198f0e1-2c3d-7000-8000-000000000001.
        run_id (str): The Temporal run id — unique per row. Key a list on this, never on `id`: retries share `id`, and a
            table keyed on it drops every retry (D26336). Example: 0198f0e1-2c3d-7000-8000-00000000000a.
        site_domain (str): The site's primary domain, or the workflow id when the site row is gone (a completed
            teardown, or a deleted site) — never blank.
        org_name (str): The owning account's name; empty when the site row is gone.
        kind (ProvisioningTaskKind):
        status (ProvisioningTaskStatus): `running` covers a continued-as-new run; `failed` covers Temporal's failed,
            terminated, timed-out and cancelled — in each of those the site did not get built, which is the distinction an
            operator is making.
        steps_total (int): Steps in this run's plan — **7** on the fleet, **5** for a vendor-hosted site (no placement,
            no zone write). `0` means progress is unknown: the run did not answer its progress query. Clients must render
            that as "unavailable", not as an empty bar. Progress is never derived from history length, which grows with
            retries and would rank a stuck run ahead of a healthy one.
        steps_done (int): Steps FINISHED — a run executing its first step reports 0.
        started_at (datetime.datetime | None | Unset): Nullable because a malformed visibility record must not 500 the
            feed; Temporal stamps a start time on every execution in practice.
        duration_s (int | None | Unset): Elapsed seconds — to the close time, or to **now** while the run is still
            going. A blank cell until a run finishes would hide exactly the runs worth looking at.
        worker_id (None | str | Unset):
        step (str | Unset): The step the run is on, as a machine key the client localises (`begin`, `placement`,
            `account`, `blueprint`, `dns`, `verify`, `activate`, or `rollback` while compensating). Blank when progress is
            unknown.
        error (None | str | Unset): Why it failed: the workflow's closing-event message, or — for a run the provisioning
            reaper timed out, where Temporal has no message at all — the reason the reaper recorded.
    """

    id: str
    run_id: str
    site_domain: str
    org_name: str
    kind: ProvisioningTaskKind
    status: ProvisioningTaskStatus
    steps_total: int
    steps_done: int
    started_at: datetime.datetime | None | Unset = UNSET
    duration_s: int | None | Unset = UNSET
    worker_id: None | str | Unset = UNSET
    step: str | Unset = UNSET
    error: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        run_id = self.run_id

        site_domain = self.site_domain

        org_name = self.org_name

        kind = self.kind.value

        status = self.status.value

        steps_total = self.steps_total

        steps_done = self.steps_done

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        duration_s: int | None | Unset
        if isinstance(self.duration_s, Unset):
            duration_s = UNSET
        else:
            duration_s = self.duration_s

        worker_id: None | str | Unset
        if isinstance(self.worker_id, Unset):
            worker_id = UNSET
        else:
            worker_id = self.worker_id

        step = self.step

        error: None | str | Unset
        if isinstance(self.error, Unset):
            error = UNSET
        else:
            error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "run_id": run_id,
                "site_domain": site_domain,
                "org_name": org_name,
                "kind": kind,
                "status": status,
                "steps_total": steps_total,
                "steps_done": steps_done,
            }
        )
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if duration_s is not UNSET:
            field_dict["duration_s"] = duration_s
        if worker_id is not UNSET:
            field_dict["worker_id"] = worker_id
        if step is not UNSET:
            field_dict["step"] = step
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        run_id = d.pop("run_id")

        site_domain = d.pop("site_domain")

        org_name = d.pop("org_name")

        kind = ProvisioningTaskKind(d.pop("kind"))

        status = ProvisioningTaskStatus(d.pop("status"))

        steps_total = d.pop("steps_total")

        steps_done = d.pop("steps_done")

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_duration_s(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_s = _parse_duration_s(d.pop("duration_s", UNSET))

        def _parse_worker_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        worker_id = _parse_worker_id(d.pop("worker_id", UNSET))

        step = d.pop("step", UNSET)

        def _parse_error(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error = _parse_error(d.pop("error", UNSET))

        provisioning_task = cls(
            id=id,
            run_id=run_id,
            site_domain=site_domain,
            org_name=org_name,
            kind=kind,
            status=status,
            steps_total=steps_total,
            steps_done=steps_done,
            started_at=started_at,
            duration_s=duration_s,
            worker_id=worker_id,
            step=step,
            error=error,
        )

        provisioning_task.additional_properties = d
        return provisioning_task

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
