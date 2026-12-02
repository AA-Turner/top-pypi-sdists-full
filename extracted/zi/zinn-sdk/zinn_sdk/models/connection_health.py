from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connection_health_state import ConnectionHealthState

T = TypeVar("T", bound="ConnectionHealth")


@_attrs_define
class ConnectionHealth:
    """
    Attributes:
        state (ConnectionHealthState): `ok` the vendor accepted the credential; `broken` the vendor refused it or the
            account has a billing problem, so the customer must reconnect or fix billing; `unknown` no verdict (the vendor
            was down, or no read-only check exists for it). `unknown` is never shown as broken.
        checked_at (datetime.datetime):
        failure_class (str): The failure class behind a `broken` or `unknown` state (`credential_invalid`,
            `provider_billing`, `provider_outage`, ...), or an empty string.
    """

    state: ConnectionHealthState
    checked_at: datetime.datetime
    failure_class: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        checked_at = self.checked_at.isoformat()

        failure_class = self.failure_class

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "checked_at": checked_at,
                "failure_class": failure_class,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ConnectionHealthState(d.pop("state"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        failure_class = d.pop("failure_class")

        connection_health = cls(
            state=state,
            checked_at=checked_at,
            failure_class=failure_class,
        )

        connection_health.additional_properties = d
        return connection_health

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
