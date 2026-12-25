from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_container_processes_response_200_limits import GetContainerProcessesResponse200Limits
    from ..models.get_container_processes_response_200_processes_item import (
        GetContainerProcessesResponse200ProcessesItem,
    )


T = TypeVar("T", bound="GetContainerProcessesResponse200")


@_attrs_define
class GetContainerProcessesResponse200:
    """
    Attributes:
        processes (list[GetContainerProcessesResponse200ProcessesItem]):
        limits (GetContainerProcessesResponse200Limits):
        paid_only (bool):
        free_plan (bool):
    """

    processes: list[GetContainerProcessesResponse200ProcessesItem]
    limits: GetContainerProcessesResponse200Limits
    paid_only: bool
    free_plan: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        processes = []
        for processes_item_data in self.processes:
            processes_item = processes_item_data.to_dict()
            processes.append(processes_item)

        limits = self.limits.to_dict()

        paid_only = self.paid_only

        free_plan = self.free_plan

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "processes": processes,
                "limits": limits,
                "paid_only": paid_only,
                "free_plan": free_plan,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_container_processes_response_200_limits import GetContainerProcessesResponse200Limits  # noqa: PLC0415
        from ..models.get_container_processes_response_200_processes_item import (
            GetContainerProcessesResponse200ProcessesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        processes = []
        _processes = d.pop("processes")
        for processes_item_data in _processes:
            processes_item = GetContainerProcessesResponse200ProcessesItem.from_dict(processes_item_data)

            processes.append(processes_item)

        limits = GetContainerProcessesResponse200Limits.from_dict(d.pop("limits"))

        paid_only = d.pop("paid_only")

        free_plan = d.pop("free_plan")

        get_container_processes_response_200 = cls(
            processes=processes,
            limits=limits,
            paid_only=paid_only,
            free_plan=free_plan,
        )

        get_container_processes_response_200.additional_properties = d
        return get_container_processes_response_200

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
