from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_wake_state_state import ContainerWakeStateState

T = TypeVar("T", bound="ContainerWakeState")


@_attrs_define
class ContainerWakeState:
    """
    Attributes:
        state (ContainerWakeStateState): `waking` this call started the wake; `asleep` a wake is already on its way;
            `running` it is awake; `paused` it is stopped (plan or limit); `unknown` no such app.
    """

    state: ContainerWakeStateState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ContainerWakeStateState(d.pop("state"))

        container_wake_state = cls(
            state=state,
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
