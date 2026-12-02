from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_update_event_component import FleetUpdateEventComponent
from ..models.fleet_update_event_outcome import FleetUpdateEventOutcome

T = TypeVar("T", bound="FleetUpdateEvent")


@_attrs_define
class FleetUpdateEvent:
    """One thing the update agent did to one box, or declined to do.

    Attributes:
        id (UUID):
        host (str): The box's name.
        host_id (UUID):
        component (FleetUpdateEventComponent):
        name (str):
        from_version (str): Empty means no version was recorded — a refusal changes nothing, so it has neither. Never
            rendered as "unchanged".
        to_version (str):
        outcome (FleetUpdateEventOutcome):
        reason (str): Required reading for a refusal. "No upgrades applied" and "upgrades refused because the provider
            would not take a snapshot" are the same empty table without it.
        actor (str): `agent:update` or `user:<id>` — the audit log's vocabulary.
        snapshot (None | str): The provider handle of the restore point this rested on. Null on a refusal; null on an
            `applied` row is a defect — it means a host was mutated with no way back.
        started_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    host: str
    host_id: UUID
    component: FleetUpdateEventComponent
    name: str
    from_version: str
    to_version: str
    outcome: FleetUpdateEventOutcome
    reason: str
    actor: str
    snapshot: None | str
    started_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        host = self.host

        host_id = str(self.host_id)

        component = self.component.value

        name = self.name

        from_version = self.from_version

        to_version = self.to_version

        outcome = self.outcome.value

        reason = self.reason

        actor = self.actor

        snapshot: None | str
        snapshot = self.snapshot

        started_at = self.started_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "host": host,
                "host_id": host_id,
                "component": component,
                "name": name,
                "from_version": from_version,
                "to_version": to_version,
                "outcome": outcome,
                "reason": reason,
                "actor": actor,
                "snapshot": snapshot,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        host = d.pop("host")

        host_id = UUID(d.pop("host_id"))

        component = FleetUpdateEventComponent(d.pop("component"))

        name = d.pop("name")

        from_version = d.pop("from_version")

        to_version = d.pop("to_version")

        outcome = FleetUpdateEventOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        actor = d.pop("actor")

        def _parse_snapshot(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        snapshot = _parse_snapshot(d.pop("snapshot"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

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

        fleet_update_event = cls(
            id=id,
            host=host,
            host_id=host_id,
            component=component,
            name=name,
            from_version=from_version,
            to_version=to_version,
            outcome=outcome,
            reason=reason,
            actor=actor,
            snapshot=snapshot,
            started_at=started_at,
            finished_at=finished_at,
        )

        fleet_update_event.additional_properties = d
        return fleet_update_event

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
