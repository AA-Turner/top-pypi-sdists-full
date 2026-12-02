from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetAgentReplicaLastActivityType0")


@_attrs_define
class FleetAgentReplicaLastActivityType0:
    """The last thing this agent actually did. Null when we cannot say, which is NOT "idle" — a brand-new replica and one
    that has quietly stopped taking work look identical here, so pair it with `live`. Only answerable for a
    `worker_host`; a control-plane pod's work lives in Temporal Visibility, and a network call per row on a paginated
    list is not a thing to do on every poll.

        Attributes:
            action (str):
            status (str):
            detail (str): Redacted by the agent. Never command output verbatim.
            at (datetime.datetime):
    """

    action: str
    status: str
    detail: str
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        status = self.status

        detail = self.detail

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "status": status,
                "detail": detail,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = d.pop("action")

        status = d.pop("status")

        detail = d.pop("detail")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        fleet_agent_replica_last_activity_type_0 = cls(
            action=action,
            status=status,
            detail=detail,
            at=at,
        )

        fleet_agent_replica_last_activity_type_0.additional_properties = d
        return fleet_agent_replica_last_activity_type_0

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
