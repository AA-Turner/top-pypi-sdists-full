from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.request_connected_server_panel_move_response_202_data_state import (
    RequestConnectedServerPanelMoveResponse202DataState,
)

T = TypeVar("T", bound="RequestConnectedServerPanelMoveResponse202Data")


@_attrs_define
class RequestConnectedServerPanelMoveResponse202Data:
    """
    Attributes:
        state (RequestConnectedServerPanelMoveResponse202DataState):
        ticket_id (None | str):
        imported (list[str]):
        skipped (list[str]):
    """

    state: RequestConnectedServerPanelMoveResponse202DataState
    ticket_id: None | str
    imported: list[str]
    skipped: list[str]

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        ticket_id: None | str
        ticket_id = self.ticket_id

        imported = self.imported

        skipped = self.skipped

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "ticket_id": ticket_id,
                "imported": imported,
                "skipped": skipped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = RequestConnectedServerPanelMoveResponse202DataState(d.pop("state"))

        def _parse_ticket_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id"))

        imported = cast(list[str], d.pop("imported"))

        skipped = cast(list[str], d.pop("skipped"))

        request_connected_server_panel_move_response_202_data = cls(
            state=state,
            ticket_id=ticket_id,
            imported=imported,
            skipped=skipped,
        )

        return request_connected_server_panel_move_response_202_data
