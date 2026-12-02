from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_preview_void_unbuilt_compute_server_response_200_data_returnable_minor import (
        AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor,
    )


T = TypeVar("T", bound="AdminPreviewVoidUnbuiltComputeServerResponse200Data")


@_attrs_define
class AdminPreviewVoidUnbuiltComputeServerResponse200Data:
    """
    Attributes:
        server_id (UUID):
        already (bool): True when the server was already voided; the figures are what that void returned.
        returnable_minor (AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor): Zinn® credit per purse
            (`trial`, `general`), integer minor units.
        total_minor (int): Sum of `returnable_minor`, integer minor units of `currency`.
        currency (str): ISO 4217 code; empty only when nothing was ever rated for the server.
    """

    server_id: UUID
    already: bool
    returnable_minor: AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor
    total_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        already = self.already

        returnable_minor = self.returnable_minor.to_dict()

        total_minor = self.total_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "already": already,
                "returnable_minor": returnable_minor,
                "total_minor": total_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_preview_void_unbuilt_compute_server_response_200_data_returnable_minor import (
            AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor,  # noqa: PLC0415
        )

        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        already = d.pop("already")

        returnable_minor = AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor.from_dict(
            d.pop("returnable_minor")
        )

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        admin_preview_void_unbuilt_compute_server_response_200_data = cls(
            server_id=server_id,
            already=already,
            returnable_minor=returnable_minor,
            total_minor=total_minor,
            currency=currency,
        )

        return admin_preview_void_unbuilt_compute_server_response_200_data
