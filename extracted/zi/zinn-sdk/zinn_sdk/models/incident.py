from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.incident_kind import IncidentKind
from ..models.incident_severity import IncidentSeverity
from ..models.incident_state import IncidentState

T = TypeVar("T", bound="Incident")


@_attrs_define
class Incident:
    """
    Attributes:
        id (UUID):
        org_id (None | UUID): The site's organisation; null for a fleet incident (a box, a platform alert).
        site_id (None | UUID):
        kind (IncidentKind): What kind of problem an incident is; the responder's playbook key.
        key (str): The detector's stable identity for this problem (`am:<fingerprint>`, `site:<id>:down`).
        title (str):
        severity (IncidentSeverity):
        customer_dark (bool): A customer's site is not reaching its visitors right now.
        state (IncidentState): `open` reported, `acting` the responder is working it, `paged` handed to a person,
            `resolved` its detector stopped reporting it.
        source (str): `alertmanager:<alertname>` or `hook:<detector>`.
        opened_at (datetime.datetime):
        last_seen_at (datetime.datetime):
        resolved_at (datetime.datetime | None):
        reports (int): How many times a detector reported it while open.
    """

    id: UUID
    org_id: None | UUID
    site_id: None | UUID
    kind: IncidentKind
    key: str
    title: str
    severity: IncidentSeverity
    customer_dark: bool
    state: IncidentState
    source: str
    opened_at: datetime.datetime
    last_seen_at: datetime.datetime
    resolved_at: datetime.datetime | None
    reports: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id: None | str
        if isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        kind = self.kind.value

        key = self.key

        title = self.title

        severity = self.severity.value

        customer_dark = self.customer_dark

        state = self.state.value

        source = self.source

        opened_at = self.opened_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        reports = self.reports

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "site_id": site_id,
                "kind": kind,
                "key": key,
                "title": title,
                "severity": severity,
                "customer_dark": customer_dark,
                "state": state,
                "source": source,
                "opened_at": opened_at,
                "last_seen_at": last_seen_at,
                "resolved_at": resolved_at,
                "reports": reports,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        org_id = _parse_org_id(d.pop("org_id"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        kind = IncidentKind(d.pop("kind"))

        key = d.pop("key")

        title = d.pop("title")

        severity = IncidentSeverity(d.pop("severity"))

        customer_dark = d.pop("customer_dark")

        state = IncidentState(d.pop("state"))

        source = d.pop("source")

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

        reports = d.pop("reports")

        incident = cls(
            id=id,
            org_id=org_id,
            site_id=site_id,
            kind=kind,
            key=key,
            title=title,
            severity=severity,
            customer_dark=customer_dark,
            state=state,
            source=source,
            opened_at=opened_at,
            last_seen_at=last_seen_at,
            resolved_at=resolved_at,
            reports=reports,
        )

        incident.additional_properties = d
        return incident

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
