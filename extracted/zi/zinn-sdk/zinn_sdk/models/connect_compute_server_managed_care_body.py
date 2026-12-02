from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connect_compute_server_managed_care_body_access import ConnectComputeServerManagedCareBodyAccess


T = TypeVar("T", bound="ConnectComputeServerManagedCareBody")


@_attrs_define
class ConnectComputeServerManagedCareBody:
    """
    Attributes:
        access (ConnectComputeServerManagedCareBodyAccess): ⛔⛔ Write-only. Never echoed, never logged, never audited;
            stored in Vault and destroyed when the connect run ends. Supply `private_key` **or** `password`.
    """

    access: ConnectComputeServerManagedCareBodyAccess

    def to_dict(self) -> dict[str, Any]:
        access = self.access.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "access": access,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connect_compute_server_managed_care_body_access import ConnectComputeServerManagedCareBodyAccess  # noqa: PLC0415

        d = dict(src_dict)
        access = ConnectComputeServerManagedCareBodyAccess.from_dict(d.pop("access"))

        connect_compute_server_managed_care_body = cls(
            access=access,
        )

        return connect_compute_server_managed_care_body
