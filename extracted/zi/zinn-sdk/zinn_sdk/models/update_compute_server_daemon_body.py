from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_compute_server_daemon_body_action import UpdateComputeServerDaemonBodyAction

T = TypeVar("T", bound="UpdateComputeServerDaemonBody")


@_attrs_define
class UpdateComputeServerDaemonBody:
    """
    Attributes:
        action (UpdateComputeServerDaemonBodyAction):
    """

    action: UpdateComputeServerDaemonBodyAction
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = UpdateComputeServerDaemonBodyAction(d.pop("action"))

        update_compute_server_daemon_body = cls(
            action=action,
        )

        update_compute_server_daemon_body.additional_properties = d
        return update_compute_server_daemon_body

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
