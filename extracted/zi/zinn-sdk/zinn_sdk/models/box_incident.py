from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.box_incident_state import BoxIncidentState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.box_incident_events_item import BoxIncidentEventsItem
    from ..models.box_incident_rebuild_type_1 import BoxIncidentRebuildType1


T = TypeVar("T", bound="BoxIncident")


@_attrs_define
class BoxIncident:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):
        state (BoxIncidentState):
        open_ (bool):
        opened_at (datetime.datetime | None | Unset):
        down_since (datetime.datetime | None | Unset):
        recovered_at (datetime.datetime | None | Unset):
        closed_at (datetime.datetime | None | Unset):
        provider (str | Unset): `hcloud`, `robot` or `test`.
        provider_ref (str | Unset):
        power_actions (int | Unset):
        last_power_action (str | Unset):
        ticket_ref (str | Unset):
        ticket_sent_at (datetime.datetime | None | Unset):
        rebuild_batch_id (None | Unset | UUID):
        dry_run (bool | Unset):
        events (list[BoxIncidentEventsItem] | Unset):
        rebuild (BoxIncidentRebuildType1 | None | Unset):
    """

    id: UUID
    worker_id: UUID
    hostname: str
    state: BoxIncidentState
    open_: bool
    opened_at: datetime.datetime | None | Unset = UNSET
    down_since: datetime.datetime | None | Unset = UNSET
    recovered_at: datetime.datetime | None | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    provider: str | Unset = UNSET
    provider_ref: str | Unset = UNSET
    power_actions: int | Unset = UNSET
    last_power_action: str | Unset = UNSET
    ticket_ref: str | Unset = UNSET
    ticket_sent_at: datetime.datetime | None | Unset = UNSET
    rebuild_batch_id: None | Unset | UUID = UNSET
    dry_run: bool | Unset = UNSET
    events: list[BoxIncidentEventsItem] | Unset = UNSET
    rebuild: BoxIncidentRebuildType1 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.box_incident_rebuild_type_1 import BoxIncidentRebuildType1  # noqa: PLC0415

        id = str(self.id)

        worker_id = str(self.worker_id)

        hostname = self.hostname

        state = self.state.value

        open_ = self.open_

        opened_at: None | str | Unset
        if isinstance(self.opened_at, Unset):
            opened_at = UNSET
        elif isinstance(self.opened_at, datetime.datetime):
            opened_at = self.opened_at.isoformat()
        else:
            opened_at = self.opened_at

        down_since: None | str | Unset
        if isinstance(self.down_since, Unset):
            down_since = UNSET
        elif isinstance(self.down_since, datetime.datetime):
            down_since = self.down_since.isoformat()
        else:
            down_since = self.down_since

        recovered_at: None | str | Unset
        if isinstance(self.recovered_at, Unset):
            recovered_at = UNSET
        elif isinstance(self.recovered_at, datetime.datetime):
            recovered_at = self.recovered_at.isoformat()
        else:
            recovered_at = self.recovered_at

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        provider = self.provider

        provider_ref = self.provider_ref

        power_actions = self.power_actions

        last_power_action = self.last_power_action

        ticket_ref = self.ticket_ref

        ticket_sent_at: None | str | Unset
        if isinstance(self.ticket_sent_at, Unset):
            ticket_sent_at = UNSET
        elif isinstance(self.ticket_sent_at, datetime.datetime):
            ticket_sent_at = self.ticket_sent_at.isoformat()
        else:
            ticket_sent_at = self.ticket_sent_at

        rebuild_batch_id: None | str | Unset
        if isinstance(self.rebuild_batch_id, Unset):
            rebuild_batch_id = UNSET
        elif isinstance(self.rebuild_batch_id, UUID):
            rebuild_batch_id = str(self.rebuild_batch_id)
        else:
            rebuild_batch_id = self.rebuild_batch_id

        dry_run = self.dry_run

        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        rebuild: dict[str, Any] | None | Unset
        if isinstance(self.rebuild, Unset):
            rebuild = UNSET
        elif isinstance(self.rebuild, BoxIncidentRebuildType1):
            rebuild = self.rebuild.to_dict()
        else:
            rebuild = self.rebuild

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "workerId": worker_id,
                "hostname": hostname,
                "state": state,
                "open": open_,
            }
        )
        if opened_at is not UNSET:
            field_dict["openedAt"] = opened_at
        if down_since is not UNSET:
            field_dict["downSince"] = down_since
        if recovered_at is not UNSET:
            field_dict["recoveredAt"] = recovered_at
        if closed_at is not UNSET:
            field_dict["closedAt"] = closed_at
        if provider is not UNSET:
            field_dict["provider"] = provider
        if provider_ref is not UNSET:
            field_dict["providerRef"] = provider_ref
        if power_actions is not UNSET:
            field_dict["powerActions"] = power_actions
        if last_power_action is not UNSET:
            field_dict["lastPowerAction"] = last_power_action
        if ticket_ref is not UNSET:
            field_dict["ticketRef"] = ticket_ref
        if ticket_sent_at is not UNSET:
            field_dict["ticketSentAt"] = ticket_sent_at
        if rebuild_batch_id is not UNSET:
            field_dict["rebuildBatchId"] = rebuild_batch_id
        if dry_run is not UNSET:
            field_dict["dryRun"] = dry_run
        if events is not UNSET:
            field_dict["events"] = events
        if rebuild is not UNSET:
            field_dict["rebuild"] = rebuild

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.box_incident_events_item import BoxIncidentEventsItem  # noqa: PLC0415
        from ..models.box_incident_rebuild_type_1 import BoxIncidentRebuildType1  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        worker_id = UUID(d.pop("workerId"))

        hostname = d.pop("hostname")

        state = BoxIncidentState(d.pop("state"))

        open_ = d.pop("open")

        def _parse_opened_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                opened_at_type_0 = datetime.datetime.fromisoformat(data)

                return opened_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        opened_at = _parse_opened_at(d.pop("openedAt", UNSET))

        def _parse_down_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                down_since_type_0 = datetime.datetime.fromisoformat(data)

                return down_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        down_since = _parse_down_since(d.pop("downSince", UNSET))

        def _parse_recovered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recovered_at_type_0 = datetime.datetime.fromisoformat(data)

                return recovered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        recovered_at = _parse_recovered_at(d.pop("recoveredAt", UNSET))

        def _parse_closed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        closed_at = _parse_closed_at(d.pop("closedAt", UNSET))

        provider = d.pop("provider", UNSET)

        provider_ref = d.pop("providerRef", UNSET)

        power_actions = d.pop("powerActions", UNSET)

        last_power_action = d.pop("lastPowerAction", UNSET)

        ticket_ref = d.pop("ticketRef", UNSET)

        def _parse_ticket_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return ticket_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ticket_sent_at = _parse_ticket_sent_at(d.pop("ticketSentAt", UNSET))

        def _parse_rebuild_batch_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rebuild_batch_id_type_0 = UUID(data)

                return rebuild_batch_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        rebuild_batch_id = _parse_rebuild_batch_id(d.pop("rebuildBatchId", UNSET))

        dry_run = d.pop("dryRun", UNSET)

        _events = d.pop("events", UNSET)
        events: list[BoxIncidentEventsItem] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = BoxIncidentEventsItem.from_dict(events_item_data)

                events.append(events_item)

        def _parse_rebuild(data: object) -> BoxIncidentRebuildType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                rebuild_type_1 = BoxIncidentRebuildType1.from_dict(data)

                return rebuild_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BoxIncidentRebuildType1 | None | Unset, data)

        rebuild = _parse_rebuild(d.pop("rebuild", UNSET))

        box_incident = cls(
            id=id,
            worker_id=worker_id,
            hostname=hostname,
            state=state,
            open_=open_,
            opened_at=opened_at,
            down_since=down_since,
            recovered_at=recovered_at,
            closed_at=closed_at,
            provider=provider,
            provider_ref=provider_ref,
            power_actions=power_actions,
            last_power_action=last_power_action,
            ticket_ref=ticket_ref,
            ticket_sent_at=ticket_sent_at,
            rebuild_batch_id=rebuild_batch_id,
            dry_run=dry_run,
            events=events,
            rebuild=rebuild,
        )

        box_incident.additional_properties = d
        return box_incident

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
