from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_power_request_action import ComputePowerRequestAction

T = TypeVar("T", bound="ComputePowerRequest")


@_attrs_define
class ComputePowerRequest:
    """What to do to the machine.

    Attributes:
        action (ComputePowerRequestAction): Vendor-neutral by design — no provider's verb. The response carries the
            **transitional** power state, never the destination.
    """

    action: ComputePowerRequestAction

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ComputePowerRequestAction(d.pop("action"))

        compute_power_request = cls(
            action=action,
        )

        return compute_power_request
