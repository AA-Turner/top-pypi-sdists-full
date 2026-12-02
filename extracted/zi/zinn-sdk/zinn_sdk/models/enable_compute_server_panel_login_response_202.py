from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_add_on_assignment import ComputeAddOnAssignment


T = TypeVar("T", bound="EnableComputeServerPanelLoginResponse202")


@_attrs_define
class EnableComputeServerPanelLoginResponse202:
    """
    Attributes:
        data (ComputeAddOnAssignment): One machine's add-on — what was bought, what it costs, and where it has got to.

            ⛔ **Never carries the licence key or the vendor's reference.** Key material belongs in Vault; a serial on a
            tenant-facing payload is a serial in every log line, every backup and every support screenshot.
    """

    data: ComputeAddOnAssignment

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
        from ..models.compute_add_on_assignment import ComputeAddOnAssignment  # noqa: PLC0415

        d = dict(src_dict)
        data = ComputeAddOnAssignment.from_dict(d.pop("data"))

        enable_compute_server_panel_login_response_202 = cls(
            data=data,
        )

        return enable_compute_server_panel_login_response_202
