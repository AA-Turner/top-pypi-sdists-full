from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.managed_care_state import ManagedCareState


T = TypeVar("T", bound="RemoveComputeServerManagedCareResponse200")


@_attrs_define
class RemoveComputeServerManagedCareResponse200:
    """
    Attributes:
        data (ManagedCareState): SERVERCARE-r1 — a machine's care lane, its mode and the add-on as offered.
    """

    data: ManagedCareState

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
        from ..models.managed_care_state import ManagedCareState  # noqa: PLC0415

        d = dict(src_dict)
        data = ManagedCareState.from_dict(d.pop("data"))

        remove_compute_server_managed_care_response_200 = cls(
            data=data,
        )

        return remove_compute_server_managed_care_response_200
