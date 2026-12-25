from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_container_processes_response_200_processes_item_kind import (
    GetContainerProcessesResponse200ProcessesItemKind,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_container_processes_response_200_processes_item_state_type_0 import (
        GetContainerProcessesResponse200ProcessesItemStateType0,
    )


T = TypeVar("T", bound="GetContainerProcessesResponse200ProcessesItem")


@_attrs_define
class GetContainerProcessesResponse200ProcessesItem:
    """
    Attributes:
        name (str):
        kind (GetContainerProcessesResponse200ProcessesItemKind):
        command (str):
        state (GetContainerProcessesResponse200ProcessesItemStateType0 | None):
        schedule (str | Unset):
    """

    name: str
    kind: GetContainerProcessesResponse200ProcessesItemKind
    command: str
    state: GetContainerProcessesResponse200ProcessesItemStateType0 | None
    schedule: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.get_container_processes_response_200_processes_item_state_type_0 import (
            GetContainerProcessesResponse200ProcessesItemStateType0,  # noqa: PLC0415
        )

        name = self.name

        kind = self.kind.value

        command = self.command

        state: dict[str, Any] | None
        if isinstance(self.state, GetContainerProcessesResponse200ProcessesItemStateType0):
            state = self.state.to_dict()
        else:
            state = self.state

        schedule = self.schedule

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "kind": kind,
                "command": command,
                "state": state,
            }
        )
        if schedule is not UNSET:
            field_dict["schedule"] = schedule

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_container_processes_response_200_processes_item_state_type_0 import (
            GetContainerProcessesResponse200ProcessesItemStateType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        name = d.pop("name")

        kind = GetContainerProcessesResponse200ProcessesItemKind(d.pop("kind"))

        command = d.pop("command")

        def _parse_state(data: object) -> GetContainerProcessesResponse200ProcessesItemStateType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                state_type_0 = GetContainerProcessesResponse200ProcessesItemStateType0.from_dict(data)

                return state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GetContainerProcessesResponse200ProcessesItemStateType0 | None, data)

        state = _parse_state(d.pop("state"))

        schedule = d.pop("schedule", UNSET)

        get_container_processes_response_200_processes_item = cls(
            name=name,
            kind=kind,
            command=command,
            state=state,
            schedule=schedule,
        )

        get_container_processes_response_200_processes_item.additional_properties = d
        return get_container_processes_response_200_processes_item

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
