from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ops_alert_severity import OpsAlertSeverity
from ..models.ops_alert_state import OpsAlertState

if TYPE_CHECKING:
    from ..models.ops_alert_event import OpsAlertEvent


T = TypeVar("T", bound="OpsAlertDetail")


@_attrs_define
class OpsAlertDetail:
    """
    Attributes:
        id (UUID):
        marker (str):
        title (str):
        body (str):
        severity (OpsAlertSeverity):
        state (OpsAlertState):
        source (str): `github:<workflow>` or `schedule:<Temporal schedule id>`.
        run_url (str):
        first_seen_at (datetime.datetime):
        opened_at (datetime.datetime): When the CURRENT occurrence began (reset on a reopen).
        last_seen_at (datetime.datetime):
        resolved_at (datetime.datetime | None):
        times_opened (int):
        acknowledged_at (datetime.datetime | None):
        acknowledged_by (str):
        events (list[OpsAlertEvent]):
    """

    id: UUID
    marker: str
    title: str
    body: str
    severity: OpsAlertSeverity
    state: OpsAlertState
    source: str
    run_url: str
    first_seen_at: datetime.datetime
    opened_at: datetime.datetime
    last_seen_at: datetime.datetime
    resolved_at: datetime.datetime | None
    times_opened: int
    acknowledged_at: datetime.datetime | None
    acknowledged_by: str
    events: list[OpsAlertEvent]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        marker = self.marker

        title = self.title

        body = self.body

        severity = self.severity.value

        state = self.state.value

        source = self.source

        run_url = self.run_url

        first_seen_at = self.first_seen_at.isoformat()

        opened_at = self.opened_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        times_opened = self.times_opened

        acknowledged_at: None | str
        if isinstance(self.acknowledged_at, datetime.datetime):
            acknowledged_at = self.acknowledged_at.isoformat()
        else:
            acknowledged_at = self.acknowledged_at

        acknowledged_by = self.acknowledged_by

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "marker": marker,
                "title": title,
                "body": body,
                "severity": severity,
                "state": state,
                "source": source,
                "run_url": run_url,
                "first_seen_at": first_seen_at,
                "opened_at": opened_at,
                "last_seen_at": last_seen_at,
                "resolved_at": resolved_at,
                "times_opened": times_opened,
                "acknowledged_at": acknowledged_at,
                "acknowledged_by": acknowledged_by,
                "events": events,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ops_alert_event import OpsAlertEvent  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        marker = d.pop("marker")

        title = d.pop("title")

        body = d.pop("body")

        severity = OpsAlertSeverity(d.pop("severity"))

        state = OpsAlertState(d.pop("state"))

        source = d.pop("source")

        run_url = d.pop("run_url")

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        opened_at = datetime.datetime.fromisoformat(d.pop("opened_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        def _parse_resolved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at"))

        times_opened = d.pop("times_opened")

        def _parse_acknowledged_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                acknowledged_at_type_0 = datetime.datetime.fromisoformat(data)

                return acknowledged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        acknowledged_at = _parse_acknowledged_at(d.pop("acknowledged_at"))

        acknowledged_by = d.pop("acknowledged_by")

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = OpsAlertEvent.from_dict(events_item_data)

            events.append(events_item)

        ops_alert_detail = cls(
            id=id,
            marker=marker,
            title=title,
            body=body,
            severity=severity,
            state=state,
            source=source,
            run_url=run_url,
            first_seen_at=first_seen_at,
            opened_at=opened_at,
            last_seen_at=last_seen_at,
            resolved_at=resolved_at,
            times_opened=times_opened,
            acknowledged_at=acknowledged_at,
            acknowledged_by=acknowledged_by,
            events=events,
        )

        ops_alert_detail.additional_properties = d
        return ops_alert_detail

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
