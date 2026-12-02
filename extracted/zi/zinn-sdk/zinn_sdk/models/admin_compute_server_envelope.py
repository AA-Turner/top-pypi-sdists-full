from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_compute_server import AdminComputeServer


T = TypeVar("T", bound="AdminComputeServerEnvelope")


@_attrs_define
class AdminComputeServerEnvelope:
    """
    Attributes:
        data (AdminComputeServer): The subset of a machine a suspension screen needs. ⛔ No addresses: an operator
            working this queue acts on nothing that needs them, and they are customer infrastructure detail.
    """

    data: AdminComputeServer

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
        from ..models.admin_compute_server import AdminComputeServer  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminComputeServer.from_dict(d.pop("data"))

        admin_compute_server_envelope = cls(
            data=data,
        )

        return admin_compute_server_envelope
