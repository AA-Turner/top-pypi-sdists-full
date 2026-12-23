from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server_panel_saving import ConnectedServerPanelSaving


T = TypeVar("T", bound="GetConnectedServerPanelMoveResponse200Data")


@_attrs_define
class GetConnectedServerPanelMoveResponse200Data:
    """
    Attributes:
        offer (ConnectedServerPanelSaving | None):
        requested_ticket_id (None | str):
    """

    offer: ConnectedServerPanelSaving | None
    requested_ticket_id: None | str

    def to_dict(self) -> dict[str, Any]:
        from ..models.connected_server_panel_saving import ConnectedServerPanelSaving  # noqa: PLC0415

        offer: dict[str, Any] | None
        if isinstance(self.offer, ConnectedServerPanelSaving):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        requested_ticket_id: None | str
        requested_ticket_id = self.requested_ticket_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "offer": offer,
                "requested_ticket_id": requested_ticket_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server_panel_saving import ConnectedServerPanelSaving  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_offer(data: object) -> ConnectedServerPanelSaving | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = ConnectedServerPanelSaving.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ConnectedServerPanelSaving | None, data)

        offer = _parse_offer(d.pop("offer"))

        def _parse_requested_ticket_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        requested_ticket_id = _parse_requested_ticket_id(d.pop("requested_ticket_id"))

        get_connected_server_panel_move_response_200_data = cls(
            offer=offer,
            requested_ticket_id=requested_ticket_id,
        )

        return get_connected_server_panel_move_response_200_data
