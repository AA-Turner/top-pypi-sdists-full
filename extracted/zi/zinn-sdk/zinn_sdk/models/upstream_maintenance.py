from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.upstream_maintenance_state import UpstreamMaintenanceState
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpstreamMaintenance")


@_attrs_define
class UpstreamMaintenance:
    """
    Attributes:
        id (UUID):
        provider (str): ⛔ **STAFF-ONLY.** The adapter that read it (`hetzner_status`). Never render this to a customer
            (§2.6).
        system_key (str): ⛔ **STAFF-ONLY.** The supplier's own name for what they are working on (`HEL1-DC3`,
            `Backbone`). It is stored so an operator can reconcile our row against their page, and it is the input to region
            attribution. Never rendered to a customer.
        external_id (str): The supplier's id for the window — the idempotency half of the key.
        state (UpstreamMaintenanceState): ⛔ `cancelled` is distinct from `completed`: nothing happened, so an incident
            we published is *withdrawn* rather than resolved, and the public timeline says so in different words.
        starts_at (datetime.datetime):
        regions (list[str]): Our region keys this window maps to. ⚠️ **Over-selects deliberately** — we store a
            location, they announce a datacentre. Empty is a real and common outcome (their billing system, a location we
            host nothing in): those rows are kept for staff and announced to nobody. Example: ['fsn1', 'nbg1'].
        component (str): The public board row this maps to (`up-compute`, `up-cdn`).
        ends_at (datetime.datetime | None | Unset): Null when the supplier announced open-ended work ("until further
            notice"). ⛔ We publish no end rather than inventing one.
        incident_slug (str | Unset): The public incident raised for it, or empty if none was.
        announced_at (datetime.datetime | None | Unset): ⭐ Null on a row with a non-empty `regions` is the interesting
            failure: the ingest worked, the attribution worked, and the announcement did not.
        first_seen_at (datetime.datetime | Unset):
        last_seen_at (datetime.datetime | Unset): Bumped every poll. ⭐ A row whose `last_seen_at` stops advancing while
            the sweep is healthy was withdrawn upstream without being cancelled.
    """

    id: UUID
    provider: str
    system_key: str
    external_id: str
    state: UpstreamMaintenanceState
    starts_at: datetime.datetime
    regions: list[str]
    component: str
    ends_at: datetime.datetime | None | Unset = UNSET
    incident_slug: str | Unset = UNSET
    announced_at: datetime.datetime | None | Unset = UNSET
    first_seen_at: datetime.datetime | Unset = UNSET
    last_seen_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider

        system_key = self.system_key

        external_id = self.external_id

        state = self.state.value

        starts_at = self.starts_at.isoformat()

        regions = self.regions

        component = self.component

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        elif isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        incident_slug = self.incident_slug

        announced_at: None | str | Unset
        if isinstance(self.announced_at, Unset):
            announced_at = UNSET
        elif isinstance(self.announced_at, datetime.datetime):
            announced_at = self.announced_at.isoformat()
        else:
            announced_at = self.announced_at

        first_seen_at: str | Unset = UNSET
        if not isinstance(self.first_seen_at, Unset):
            first_seen_at = self.first_seen_at.isoformat()

        last_seen_at: str | Unset = UNSET
        if not isinstance(self.last_seen_at, Unset):
            last_seen_at = self.last_seen_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "system_key": system_key,
                "external_id": external_id,
                "state": state,
                "starts_at": starts_at,
                "regions": regions,
                "component": component,
            }
        )
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if incident_slug is not UNSET:
            field_dict["incident_slug"] = incident_slug
        if announced_at is not UNSET:
            field_dict["announced_at"] = announced_at
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = d.pop("provider")

        system_key = d.pop("system_key")

        external_id = d.pop("external_id")

        state = UpstreamMaintenanceState(d.pop("state"))

        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        regions = cast(list[str], d.pop("regions"))

        component = d.pop("component")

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

        incident_slug = d.pop("incident_slug", UNSET)

        def _parse_announced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                announced_at_type_0 = datetime.datetime.fromisoformat(data)

                return announced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        announced_at = _parse_announced_at(d.pop("announced_at", UNSET))

        _first_seen_at = d.pop("first_seen_at", UNSET)
        first_seen_at: datetime.datetime | Unset
        if isinstance(_first_seen_at, Unset):
            first_seen_at = UNSET
        else:
            first_seen_at = datetime.datetime.fromisoformat(_first_seen_at)

        _last_seen_at = d.pop("last_seen_at", UNSET)
        last_seen_at: datetime.datetime | Unset
        if isinstance(_last_seen_at, Unset):
            last_seen_at = UNSET
        else:
            last_seen_at = datetime.datetime.fromisoformat(_last_seen_at)

        upstream_maintenance = cls(
            id=id,
            provider=provider,
            system_key=system_key,
            external_id=external_id,
            state=state,
            starts_at=starts_at,
            regions=regions,
            component=component,
            ends_at=ends_at,
            incident_slug=incident_slug,
            announced_at=announced_at,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
        )

        upstream_maintenance.additional_properties = d
        return upstream_maintenance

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
