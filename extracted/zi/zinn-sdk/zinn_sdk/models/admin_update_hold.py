from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_update_hold_scope import AdminUpdateHoldScope
from ..models.admin_update_hold_source import AdminUpdateHoldSource
from ..models.admin_update_hold_state import AdminUpdateHoldState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminUpdateHold")


@_attrs_define
class AdminUpdateHold:
    """
    Attributes:
        id (UUID):
        scope (AdminUpdateHoldScope):
        plugin (str):
        version (str):
        state (AdminUpdateHoldState):
        site_id (str | Unset):
        domain (str | Unset):
        previous_version (str | Unset):
        reason (str | Unset):
        source (AdminUpdateHoldSource | Unset):
        incidents (int | Unset):
        created_by (str | Unset):
        created_at (datetime.datetime | Unset):
        released_at (datetime.datetime | None | Unset):
        released_by (str | Unset):
    """

    id: UUID
    scope: AdminUpdateHoldScope
    plugin: str
    version: str
    state: AdminUpdateHoldState
    site_id: str | Unset = UNSET
    domain: str | Unset = UNSET
    previous_version: str | Unset = UNSET
    reason: str | Unset = UNSET
    source: AdminUpdateHoldSource | Unset = UNSET
    incidents: int | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    released_at: datetime.datetime | None | Unset = UNSET
    released_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        plugin = self.plugin

        version = self.version

        state = self.state.value

        site_id = self.site_id

        domain = self.domain

        previous_version = self.previous_version

        reason = self.reason

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        incidents = self.incidents

        created_by = self.created_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        released_at: None | str | Unset
        if isinstance(self.released_at, Unset):
            released_at = UNSET
        elif isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        released_by = self.released_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "plugin": plugin,
                "version": version,
                "state": state,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if previous_version is not UNSET:
            field_dict["previous_version"] = previous_version
        if reason is not UNSET:
            field_dict["reason"] = reason
        if source is not UNSET:
            field_dict["source"] = source
        if incidents is not UNSET:
            field_dict["incidents"] = incidents
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if released_at is not UNSET:
            field_dict["released_at"] = released_at
        if released_by is not UNSET:
            field_dict["released_by"] = released_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = AdminUpdateHoldScope(d.pop("scope"))

        plugin = d.pop("plugin")

        version = d.pop("version")

        state = AdminUpdateHoldState(d.pop("state"))

        site_id = d.pop("site_id", UNSET)

        domain = d.pop("domain", UNSET)

        previous_version = d.pop("previous_version", UNSET)

        reason = d.pop("reason", UNSET)

        _source = d.pop("source", UNSET)
        source: AdminUpdateHoldSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = AdminUpdateHoldSource(_source)

        incidents = d.pop("incidents", UNSET)

        created_by = d.pop("created_by", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_at = _parse_released_at(d.pop("released_at", UNSET))

        released_by = d.pop("released_by", UNSET)

        admin_update_hold = cls(
            id=id,
            scope=scope,
            plugin=plugin,
            version=version,
            state=state,
            site_id=site_id,
            domain=domain,
            previous_version=previous_version,
            reason=reason,
            source=source,
            incidents=incidents,
            created_by=created_by,
            created_at=created_at,
            released_at=released_at,
            released_by=released_by,
        )

        admin_update_hold.additional_properties = d
        return admin_update_hold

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
