from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_right_size_reason import ComputeServerRightSizeReason
from ..models.compute_server_right_size_state import ComputeServerRightSizeState

T = TypeVar("T", bound="ComputeServerRightSize")


@_attrs_define
class ComputeServerRightSize:
    """Whether the server's plan fits its week of use. `state` is `undersized`, `oversized`, `right` or `not_enough_data`;
    `reason` is `cpu`, `memory`, `idle`, `ok`, `history` or `gaps`. `memoryKnown` is false when the in-server reader is
    off, and then the server is never called `oversized`.

        Attributes:
            state (ComputeServerRightSizeState):
            reason (ComputeServerRightSizeReason):
            cpu_p95_percent (float | None):
            memory_p95_percent (float | None):
            memory_known (bool):
    """

    state: ComputeServerRightSizeState
    reason: ComputeServerRightSizeReason
    cpu_p95_percent: float | None
    memory_p95_percent: float | None
    memory_known: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        reason = self.reason.value

        cpu_p95_percent: float | None
        cpu_p95_percent = self.cpu_p95_percent

        memory_p95_percent: float | None
        memory_p95_percent = self.memory_p95_percent

        memory_known = self.memory_known

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "reason": reason,
                "cpuP95Percent": cpu_p95_percent,
                "memoryP95Percent": memory_p95_percent,
                "memoryKnown": memory_known,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ComputeServerRightSizeState(d.pop("state"))

        reason = ComputeServerRightSizeReason(d.pop("reason"))

        def _parse_cpu_p95_percent(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_p95_percent = _parse_cpu_p95_percent(d.pop("cpuP95Percent"))

        def _parse_memory_p95_percent(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        memory_p95_percent = _parse_memory_p95_percent(d.pop("memoryP95Percent"))

        memory_known = d.pop("memoryKnown")

        compute_server_right_size = cls(
            state=state,
            reason=reason,
            cpu_p95_percent=cpu_p95_percent,
            memory_p95_percent=memory_p95_percent,
            memory_known=memory_known,
        )

        compute_server_right_size.additional_properties = d
        return compute_server_right_size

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
