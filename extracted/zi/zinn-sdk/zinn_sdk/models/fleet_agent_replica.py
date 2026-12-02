from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_agent_kind import FleetAgentKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.fleet_agent_replica_last_activity_type_0 import FleetAgentReplicaLastActivityType0
    from ..models.fleet_agent_replica_queues_item import FleetAgentReplicaQueuesItem


T = TypeVar("T", bound="FleetAgentReplica")


@_attrs_define
class FleetAgentReplica:
    """One **running agent process** — not a server. Ephemeral: keyed on a per-process identity, refreshed on each
    heartbeat, deleted on clean exit and reaped once it goes quiet. This is the population that used to be rendered as
    fleet servers (docs/42 §4).

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            instance_id (str): The process's own identity — the pod name in Kubernetes, the machine or container name for a
                host agent. Unique, and deliberately ephemeral.
            kind (FleetAgentKind): What an agent process is. `worker_host` runs on a box that hosts customer sites and
                attaches to a fleet server; `control_plane` is a Kubernetes replica that only polls the Temporal task queues and
                hosts nothing.
            worker_id (None | UUID): The fleet server this replica serves; null for a `control_plane` replica, which serves
                none.
            hostname (str):
            region (str):
            agent_version (str):
            version_known (bool): False when the agent is reporting the un-set Ansible default rather than a real build, so
                the console can flag it instead of rendering a placeholder as though it were a version. The field exists to
                answer "is this box running the current agent?", which it cannot while every host reports one string.
            task_queues (list[str]): The Temporal task queues this process is polling.
            queues (list[FleetAgentReplicaQueuesItem]): The same queues, each with what it is RESPONSIBLE for. Names alone
                tell an operator which strings a process polls, not what stops working if it dies.
            purpose (str): One sentence describing what this process is for. For a `worker_host` it also states why its
                queue list is empty — that is correct rather than broken, because a worker host serves no Temporal queue and
                polls the engine over HTTP instead.
            live (bool): Recomputed from `last_seen_at` on every read rather than implied by the row existing — the reaper
                deletes on a timer, so between sweeps a stale row is still present and must not be drawn as current.
            started_at (datetime.datetime): When this process started (never refreshed by a heartbeat), so a crash-loop
                shows as a resetting age.
            last_seen_at (datetime.datetime):
            last_activity (FleetAgentReplicaLastActivityType0 | None | Unset): The last thing this agent actually did. Null
                when we cannot say, which is NOT "idle" — a brand-new replica and one that has quietly stopped taking work look
                identical here, so pair it with `live`. Only answerable for a `worker_host`; a control-plane pod's work lives in
                Temporal Visibility, and a network call per row on a paginated list is not a thing to do on every poll.
    """

    id: UUID
    instance_id: str
    kind: FleetAgentKind
    worker_id: None | UUID
    hostname: str
    region: str
    agent_version: str
    version_known: bool
    task_queues: list[str]
    queues: list[FleetAgentReplicaQueuesItem]
    purpose: str
    live: bool
    started_at: datetime.datetime
    last_seen_at: datetime.datetime
    last_activity: FleetAgentReplicaLastActivityType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.fleet_agent_replica_last_activity_type_0 import FleetAgentReplicaLastActivityType0  # noqa: PLC0415

        id = str(self.id)

        instance_id = self.instance_id

        kind = self.kind.value

        worker_id: None | str
        if isinstance(self.worker_id, UUID):
            worker_id = str(self.worker_id)
        else:
            worker_id = self.worker_id

        hostname = self.hostname

        region = self.region

        agent_version = self.agent_version

        version_known = self.version_known

        task_queues = self.task_queues

        queues = []
        for queues_item_data in self.queues:
            queues_item = queues_item_data.to_dict()
            queues.append(queues_item)

        purpose = self.purpose

        live = self.live

        started_at = self.started_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        last_activity: dict[str, Any] | None | Unset
        if isinstance(self.last_activity, Unset):
            last_activity = UNSET
        elif isinstance(self.last_activity, FleetAgentReplicaLastActivityType0):
            last_activity = self.last_activity.to_dict()
        else:
            last_activity = self.last_activity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "instance_id": instance_id,
                "kind": kind,
                "worker_id": worker_id,
                "hostname": hostname,
                "region": region,
                "agent_version": agent_version,
                "version_known": version_known,
                "task_queues": task_queues,
                "queues": queues,
                "purpose": purpose,
                "live": live,
                "started_at": started_at,
                "last_seen_at": last_seen_at,
            }
        )
        if last_activity is not UNSET:
            field_dict["last_activity"] = last_activity

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_agent_replica_last_activity_type_0 import FleetAgentReplicaLastActivityType0  # noqa: PLC0415
        from ..models.fleet_agent_replica_queues_item import FleetAgentReplicaQueuesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        instance_id = d.pop("instance_id")

        kind = FleetAgentKind(d.pop("kind"))

        def _parse_worker_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                worker_id_type_0 = UUID(data)

                return worker_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        worker_id = _parse_worker_id(d.pop("worker_id"))

        hostname = d.pop("hostname")

        region = d.pop("region")

        agent_version = d.pop("agent_version")

        version_known = d.pop("version_known")

        task_queues = cast(list[str], d.pop("task_queues"))

        queues = []
        _queues = d.pop("queues")
        for queues_item_data in _queues:
            queues_item = FleetAgentReplicaQueuesItem.from_dict(queues_item_data)

            queues.append(queues_item)

        purpose = d.pop("purpose")

        live = d.pop("live")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        def _parse_last_activity(data: object) -> FleetAgentReplicaLastActivityType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_activity_type_0 = FleetAgentReplicaLastActivityType0.from_dict(data)

                return last_activity_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(FleetAgentReplicaLastActivityType0 | None | Unset, data)

        last_activity = _parse_last_activity(d.pop("last_activity", UNSET))

        fleet_agent_replica = cls(
            id=id,
            instance_id=instance_id,
            kind=kind,
            worker_id=worker_id,
            hostname=hostname,
            region=region,
            agent_version=agent_version,
            version_known=version_known,
            task_queues=task_queues,
            queues=queues,
            purpose=purpose,
            live=live,
            started_at=started_at,
            last_seen_at=last_seen_at,
            last_activity=last_activity,
        )

        fleet_agent_replica.additional_properties = d
        return fleet_agent_replica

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
