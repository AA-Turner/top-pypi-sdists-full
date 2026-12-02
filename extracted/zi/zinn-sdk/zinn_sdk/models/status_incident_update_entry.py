from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_incident_update_entry_state import StatusIncidentUpdateEntryState
from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusIncidentUpdateEntry")


@_attrs_define
class StatusIncidentUpdateEntry:
    """One timeline entry. Append-only.

    Attributes:
        id (UUID):
        state (StatusIncidentUpdateEntryState):
        body (str):
        created_at (datetime.datetime):
        created_by (str | Unset):
    """

    id: UUID
    state: StatusIncidentUpdateEntryState
    body: str
    created_at: datetime.datetime
    created_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        body = self.body

        created_at = self.created_at.isoformat()

        created_by = self.created_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
                "body": body,
                "created_at": created_at,
            }
        )
        if created_by is not UNSET:
            field_dict["created_by"] = created_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = StatusIncidentUpdateEntryState(d.pop("state"))

        body = d.pop("body")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        created_by = d.pop("created_by", UNSET)

        status_incident_update_entry = cls(
            id=id,
            state=state,
            body=body,
            created_at=created_at,
            created_by=created_by,
        )

        status_incident_update_entry.additional_properties = d
        return status_incident_update_entry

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
