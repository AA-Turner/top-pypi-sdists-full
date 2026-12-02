from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_server_plan import ComputeServerPlan


T = TypeVar("T", bound="GetComputeServerPlanResponse200")


@_attrs_define
class GetComputeServerPlanResponse200:
    """
    Attributes:
        data (ComputeServerPlan): What a machine costs today, what else it could carry, and what may change.
    """

    data: ComputeServerPlan

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_plan import ComputeServerPlan  # noqa: PLC0415

        d = dict(src_dict)
        data = ComputeServerPlan.from_dict(d.pop("data"))

        get_compute_server_plan_response_200 = cls(
            data=data,
        )

        return get_compute_server_plan_response_200
