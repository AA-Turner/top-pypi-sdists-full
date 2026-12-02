from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.managed_care_connection import ManagedCareConnection


T = TypeVar("T", bound="ConnectComputeServerManagedCareResponse202")


@_attrs_define
class ConnectComputeServerManagedCareResponse202:
    """
    Attributes:
        data (ManagedCareConnection): SERVERCARE-r2 — is the machine connected, what is pending, what was patched when.
            Never carries installer output or the token.
    """

    data: ManagedCareConnection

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
        from ..models.managed_care_connection import ManagedCareConnection  # noqa: PLC0415

        d = dict(src_dict)
        data = ManagedCareConnection.from_dict(d.pop("data"))

        connect_compute_server_managed_care_response_202 = cls(
            data=data,
        )

        return connect_compute_server_managed_care_response_202
