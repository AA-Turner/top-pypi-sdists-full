from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_deflection_incident_kind import TicketDeflectionIncidentKind
from ..models.ticket_deflection_incident_severity import TicketDeflectionIncidentSeverity
from ..models.ticket_deflection_incident_state import TicketDeflectionIncidentState
from ..types import UNSET, Unset

T = TypeVar("T", bound="TicketDeflectionIncident")


@_attrs_define
class TicketDeflectionIncident:
    """One OPEN public status incident this customer is plausibly affected by (W26-N, 2026-08-24). ⚖️ Owner: *"does it
    count for outages and like tell them this is caused by x outage and we are working on it already no need to submit a
    ticket type of thing and link them to status to follow for updates when it's resolved."* ⛔ Relevance is a real test,
    not a decoration: a maintenance window is offered only when it touches a region this organisation actually has a
    site in, and only while the window is OPEN. Telling a customer a known outage explains them when it does not is
    worse than saying nothing — they go away, the fault stays, and they come back having been told to wait for a fix
    that was never coming.

        Attributes:
            slug (str):
            kind (TicketDeflectionIncidentKind):
            state (TicketDeflectionIncidentState): ⛔ `scheduled` is for MAINTENANCE only. It exists because announced work
                had to borrow an incident's opening state and every planned window on the public board was therefore badged
                "Investigating" — which to a reader means *we do not yet know what is wrong*.
            severity (TicketDeflectionIncidentSeverity):
            title (str): ⛔ PROSE, already in the reader's locale — deliberately unlike
                `TicketDeflectionFinding.message_key`. An incident's copy is written by a human during an event and translated
                on publish, so no catalogue entry for it can exist: the text did not exist when the client was built.
            body (str):
            components (list[str]):
            starts_at (datetime.datetime | None | Unset):
            ends_at (datetime.datetime | None | Unset):
    """

    slug: str
    kind: TicketDeflectionIncidentKind
    state: TicketDeflectionIncidentState
    severity: TicketDeflectionIncidentSeverity
    title: str
    body: str
    components: list[str]
    starts_at: datetime.datetime | None | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        kind = self.kind.value

        state = self.state.value

        severity = self.severity.value

        title = self.title

        body = self.body

        components = self.components

        starts_at: None | str | Unset
        if isinstance(self.starts_at, Unset):
            starts_at = UNSET
        elif isinstance(self.starts_at, datetime.datetime):
            starts_at = self.starts_at.isoformat()
        else:
            starts_at = self.starts_at

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        elif isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "kind": kind,
                "state": state,
                "severity": severity,
                "title": title,
                "body": body,
                "components": components,
            }
        )
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        kind = TicketDeflectionIncidentKind(d.pop("kind"))

        state = TicketDeflectionIncidentState(d.pop("state"))

        severity = TicketDeflectionIncidentSeverity(d.pop("severity"))

        title = d.pop("title")

        body = d.pop("body")

        components = cast(list[str], d.pop("components"))

        def _parse_starts_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        starts_at = _parse_starts_at(d.pop("starts_at", UNSET))

        def _parse_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ends_at = _parse_ends_at(d.pop("ends_at", UNSET))

        ticket_deflection_incident = cls(
            slug=slug,
            kind=kind,
            state=state,
            severity=severity,
            title=title,
            body=body,
            components=components,
            starts_at=starts_at,
            ends_at=ends_at,
        )

        ticket_deflection_incident.additional_properties = d
        return ticket_deflection_incident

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
