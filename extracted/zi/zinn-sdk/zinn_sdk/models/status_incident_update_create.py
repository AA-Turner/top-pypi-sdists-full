from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.status_incident_update_create_state import StatusIncidentUpdateCreateState

T = TypeVar("T", bound="StatusIncidentUpdateCreate")


@_attrs_define
class StatusIncidentUpdateCreate:
    """
    Attributes:
        state (StatusIncidentUpdateCreateState):
        body (str):
    """

    state: StatusIncidentUpdateCreateState
    body: str

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        body = self.body

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "body": body,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = StatusIncidentUpdateCreateState(d.pop("state"))

        body = d.pop("body")

        status_incident_update_create = cls(
            state=state,
            body=body,
        )

        return status_incident_update_create
