from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.request_connected_server_panel_move_response_202_data import (
        RequestConnectedServerPanelMoveResponse202Data,
    )


T = TypeVar("T", bound="RequestConnectedServerPanelMoveResponse202")


@_attrs_define
class RequestConnectedServerPanelMoveResponse202:
    """
    Attributes:
        data (RequestConnectedServerPanelMoveResponse202Data):
    """

    data: RequestConnectedServerPanelMoveResponse202Data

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
        from ..models.request_connected_server_panel_move_response_202_data import (
            RequestConnectedServerPanelMoveResponse202Data,  # noqa: PLC0415
        )

        d = dict(src_dict)
        data = RequestConnectedServerPanelMoveResponse202Data.from_dict(d.pop("data"))

        request_connected_server_panel_move_response_202 = cls(
            data=data,
        )

        return request_connected_server_panel_move_response_202
