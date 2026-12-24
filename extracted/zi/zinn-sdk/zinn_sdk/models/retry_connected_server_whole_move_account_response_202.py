from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server_whole_move import ConnectedServerWholeMove


T = TypeVar("T", bound="RetryConnectedServerWholeMoveAccountResponse202")


@_attrs_define
class RetryConnectedServerWholeMoveAccountResponse202:
    """
    Attributes:
        data (ConnectedServerWholeMove): A whole-server move off a cPanel or Plesk box onto one of the organisation's
            own servers (P092).
    """

    data: ConnectedServerWholeMove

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
        from ..models.connected_server_whole_move import ConnectedServerWholeMove  # noqa: PLC0415

        d = dict(src_dict)
        data = ConnectedServerWholeMove.from_dict(d.pop("data"))

        retry_connected_server_whole_move_account_response_202 = cls(
            data=data,
        )

        return retry_connected_server_whole_move_account_response_202
