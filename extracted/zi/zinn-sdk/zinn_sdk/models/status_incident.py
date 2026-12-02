from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_incident_kind import StatusIncidentKind
from ..models.status_incident_severity import StatusIncidentSeverity
from ..models.status_incident_state import StatusIncidentState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.status_incident_update_entry import StatusIncidentUpdateEntry


T = TypeVar("T", bound="StatusIncident")


@_attrs_define
class StatusIncident:
    """The **staff** view of an incident. Deliberately a different shape from what the public page receives:
    `internal_note` and `created_by` are staff fields, and the published projection is built field-by-field so they
    cannot leak by being forgotten.

        Attributes:
            id (UUID):
            slug (str): Stable id and public permalink; re-posting it updates the incident. Example: 2026-08-12-mail.
            kind (StatusIncidentKind):
            severity (StatusIncidentSeverity): `warning` degrades the components it names; `critical` takes them to outage.
            state (StatusIncidentState):
            title (str):
            components (list[str]):
            created_at (datetime.datetime):
            body (str | Unset):
            starts_at (datetime.datetime | None | Unset):
            ends_at (datetime.datetime | None | Unset):
            updated_at (datetime.datetime | Unset):
            resolved_at (datetime.datetime | None | Unset):
            published_at (datetime.datetime | None | Unset): ⭐ **null means the public cannot see this incident.** It exists
                for us and the board is stale — which is the one outcome an operator must never have to guess at, so it is a
                field rather than a log line.
            created_by (str | Unset): Staff-only. Never published.
            internal_note (str | Unset): Staff-only. Never published.
            locales_translated (list[str] | Unset): Locales whose translation of this incident is finished (§2.19).
            updates (list[StatusIncidentUpdateEntry] | Unset):
            publish_error (str | Unset): Present on write responses. Empty when the board was updated; otherwise the reason
                it was not, so a saved-but-not-public incident is visible on the screen.
    """

    id: UUID
    slug: str
    kind: StatusIncidentKind
    severity: StatusIncidentSeverity
    state: StatusIncidentState
    title: str
    components: list[str]
    created_at: datetime.datetime
    body: str | Unset = UNSET
    starts_at: datetime.datetime | None | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    created_by: str | Unset = UNSET
    internal_note: str | Unset = UNSET
    locales_translated: list[str] | Unset = UNSET
    updates: list[StatusIncidentUpdateEntry] | Unset = UNSET
    publish_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        kind = self.kind.value

        severity = self.severity.value

        state = self.state.value

        title = self.title

        components = self.components

        created_at = self.created_at.isoformat()

        body = self.body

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

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        created_by = self.created_by

        internal_note = self.internal_note

        locales_translated: list[str] | Unset = UNSET
        if not isinstance(self.locales_translated, Unset):
            locales_translated = self.locales_translated

        updates: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.updates, Unset):
            updates = []
            for updates_item_data in self.updates:
                updates_item = updates_item_data.to_dict()
                updates.append(updates_item)

        publish_error = self.publish_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "kind": kind,
                "severity": severity,
                "state": state,
                "title": title,
                "components": components,
                "created_at": created_at,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if published_at is not UNSET:
            field_dict["published_at"] = published_at
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if internal_note is not UNSET:
            field_dict["internal_note"] = internal_note
        if locales_translated is not UNSET:
            field_dict["locales_translated"] = locales_translated
        if updates is not UNSET:
            field_dict["updates"] = updates
        if publish_error is not UNSET:
            field_dict["publish_error"] = publish_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_incident_update_entry import StatusIncidentUpdateEntry  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        kind = StatusIncidentKind(d.pop("kind"))

        severity = StatusIncidentSeverity(d.pop("severity"))

        state = StatusIncidentState(d.pop("state"))

        title = d.pop("title")

        components = cast(list[str], d.pop("components"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        body = d.pop("body", UNSET)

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

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        def _parse_published_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        published_at = _parse_published_at(d.pop("published_at", UNSET))

        created_by = d.pop("created_by", UNSET)

        internal_note = d.pop("internal_note", UNSET)

        locales_translated = cast(list[str], d.pop("locales_translated", UNSET))

        _updates = d.pop("updates", UNSET)
        updates: list[StatusIncidentUpdateEntry] | Unset = UNSET
        if _updates is not UNSET:
            updates = []
            for updates_item_data in _updates:
                updates_item = StatusIncidentUpdateEntry.from_dict(updates_item_data)

                updates.append(updates_item)

        publish_error = d.pop("publish_error", UNSET)

        status_incident = cls(
            id=id,
            slug=slug,
            kind=kind,
            severity=severity,
            state=state,
            title=title,
            components=components,
            created_at=created_at,
            body=body,
            starts_at=starts_at,
            ends_at=ends_at,
            updated_at=updated_at,
            resolved_at=resolved_at,
            published_at=published_at,
            created_by=created_by,
            internal_note=internal_note,
            locales_translated=locales_translated,
            updates=updates,
            publish_error=publish_error,
        )

        status_incident.additional_properties = d
        return status_incident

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
