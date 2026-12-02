from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_action_request_action import FleetActionRequestAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="FleetActionRequest")


@_attrs_define
class FleetActionRequest:
    """A whitelisted remote command. The restarts run via the host agent and need `fleet.exec`; drain/undrain are engine-
    side placement flips and need `fleet.manage`.

        Attributes:
            action (FleetActionRequestAction):
            reason (str | Unset): Staff note recorded in the audit log alongside the command.
    """

    action: FleetActionRequestAction
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = FleetActionRequestAction(d.pop("action"))

        reason = d.pop("reason", UNSET)

        fleet_action_request = cls(
            action=action,
            reason=reason,
        )

        fleet_action_request.additional_properties = d
        return fleet_action_request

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
