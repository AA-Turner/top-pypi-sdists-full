from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_wake_state_state import ContainerWakeStateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerWakeState")


@_attrs_define
class ContainerWakeState:
    """
    Attributes:
        state (ContainerWakeStateState): `waking` this call started the wake; `asleep` a wake is already on its way;
            `running` it is awake; `paused` it is stopped (plan or limit); `unknown` no such app.
        hold_seconds (int | Unset): How many seconds the app's page server may let a request that is not a browser page
            wait for the app (0 = it answers at once).
    """

    state: ContainerWakeStateState
    hold_seconds: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        hold_seconds = self.hold_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )
        if hold_seconds is not UNSET:
            field_dict["hold_seconds"] = hold_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ContainerWakeStateState(d.pop("state"))

        hold_seconds = d.pop("hold_seconds", UNSET)

        container_wake_state = cls(
            state=state,
            hold_seconds=hold_seconds,
        )

        container_wake_state.additional_properties = d
        return container_wake_state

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
