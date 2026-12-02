from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.managed_care_state import ManagedCareState


T = TypeVar("T", bound="AddComputeServerManagedCareResponse201")


@_attrs_define
class AddComputeServerManagedCareResponse201:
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

        add_compute_server_managed_care_response_201 = cls(
            data=data,
        )

        return add_compute_server_managed_care_response_201
