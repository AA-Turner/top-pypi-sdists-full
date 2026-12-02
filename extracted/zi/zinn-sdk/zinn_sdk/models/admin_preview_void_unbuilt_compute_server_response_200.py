from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_preview_void_unbuilt_compute_server_response_200_data import (
        AdminPreviewVoidUnbuiltComputeServerResponse200Data,
    )


T = TypeVar("T", bound="AdminPreviewVoidUnbuiltComputeServerResponse200")


@_attrs_define
class AdminPreviewVoidUnbuiltComputeServerResponse200:
    """
    Attributes:
        data (AdminPreviewVoidUnbuiltComputeServerResponse200Data):
    """

    data: AdminPreviewVoidUnbuiltComputeServerResponse200Data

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
        from ..models.admin_preview_void_unbuilt_compute_server_response_200_data import (
            AdminPreviewVoidUnbuiltComputeServerResponse200Data,  # noqa: PLC0415
        )

        d = dict(src_dict)
        data = AdminPreviewVoidUnbuiltComputeServerResponse200Data.from_dict(d.pop("data"))

        admin_preview_void_unbuilt_compute_server_response_200 = cls(
            data=data,
        )

        return admin_preview_void_unbuilt_compute_server_response_200
