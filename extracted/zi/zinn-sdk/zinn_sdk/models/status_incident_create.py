from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.status_incident_create_kind import StatusIncidentCreateKind
from ..models.status_incident_create_severity import StatusIncidentCreateSeverity
from ..models.status_incident_create_state import StatusIncidentCreateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusIncidentCreate")


@_attrs_define
class StatusIncidentCreate:
    """
    Attributes:
        slug (str):
        title (str):
        components (list[str]): ⛔ At least one, and every id must be a real component. An incident affecting nothing
            colours no row, so it would publish a headline with no visible cause.
        body (str | Unset):
        kind (StatusIncidentCreateKind | Unset):  Default: StatusIncidentCreateKind.INCIDENT.
        severity (StatusIncidentCreateSeverity | Unset):  Default: StatusIncidentCreateSeverity.WARNING.
        state (StatusIncidentCreateState | Unset):  Default: StatusIncidentCreateState.INVESTIGATING.
        starts_at (datetime.datetime | None | Unset): Required for `maintenance` — a window with no start never opens.
        ends_at (datetime.datetime | None | Unset):
        internal_note (str | Unset): Staff-only. Never published.
    """

    slug: str
    title: str
    components: list[str]
    body: str | Unset = UNSET
    kind: StatusIncidentCreateKind | Unset = StatusIncidentCreateKind.INCIDENT
    severity: StatusIncidentCreateSeverity | Unset = StatusIncidentCreateSeverity.WARNING
    state: StatusIncidentCreateState | Unset = StatusIncidentCreateState.INVESTIGATING
    starts_at: datetime.datetime | None | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    internal_note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        components = self.components

        body = self.body

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        severity: str | Unset = UNSET
        if not isinstance(self.severity, Unset):
            severity = self.severity.value

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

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

        internal_note = self.internal_note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "title": title,
                "components": components,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if kind is not UNSET:
            field_dict["kind"] = kind
        if severity is not UNSET:
            field_dict["severity"] = severity
        if state is not UNSET:
            field_dict["state"] = state
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if internal_note is not UNSET:
            field_dict["internal_note"] = internal_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        title = d.pop("title")

        components = cast(list[str], d.pop("components"))

        body = d.pop("body", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: StatusIncidentCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = StatusIncidentCreateKind(_kind)

        _severity = d.pop("severity", UNSET)
        severity: StatusIncidentCreateSeverity | Unset
        if isinstance(_severity, Unset):
            severity = UNSET
        else:
            severity = StatusIncidentCreateSeverity(_severity)

        _state = d.pop("state", UNSET)
        state: StatusIncidentCreateState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = StatusIncidentCreateState(_state)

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

        internal_note = d.pop("internal_note", UNSET)

        status_incident_create = cls(
            slug=slug,
            title=title,
            components=components,
            body=body,
            kind=kind,
            severity=severity,
            state=state,
            starts_at=starts_at,
            ends_at=ends_at,
            internal_note=internal_note,
        )

        return status_incident_create
