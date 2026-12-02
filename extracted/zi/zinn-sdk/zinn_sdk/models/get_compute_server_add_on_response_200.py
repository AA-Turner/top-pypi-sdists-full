from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_add_on_assignment import ComputeAddOnAssignment


T = TypeVar("T", bound="GetComputeServerAddOnResponse200")


@_attrs_define
class GetComputeServerAddOnResponse200:
    """
    Attributes:
        data (ComputeAddOnAssignment | None):
        last_failure (ComputeAddOnAssignment | None): The newest add-on attempt on this machine when it FAILED and
            nothing has replaced it; otherwise `null`. Always `null` while `data` is set.
    """

    data: ComputeAddOnAssignment | None
    last_failure: ComputeAddOnAssignment | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_add_on_assignment import ComputeAddOnAssignment  # noqa: PLC0415

        data: dict[str, Any] | None
        if isinstance(self.data, ComputeAddOnAssignment):
            data = self.data.to_dict()
        else:
            data = self.data

        last_failure: dict[str, Any] | None
        if isinstance(self.last_failure, ComputeAddOnAssignment):
            last_failure = self.last_failure.to_dict()
        else:
            last_failure = self.last_failure

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "last_failure": last_failure,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_add_on_assignment import ComputeAddOnAssignment  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_data(data: object) -> ComputeAddOnAssignment | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_1 = ComputeAddOnAssignment.from_dict(data)

                return data_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeAddOnAssignment | None, data)

        data = _parse_data(d.pop("data"))

        def _parse_last_failure(data: object) -> ComputeAddOnAssignment | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_failure_type_1 = ComputeAddOnAssignment.from_dict(data)

                return last_failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeAddOnAssignment | None, data)

        last_failure = _parse_last_failure(d.pop("last_failure"))

        get_compute_server_add_on_response_200 = cls(
            data=data,
            last_failure=last_failure,
        )

        return get_compute_server_add_on_response_200
