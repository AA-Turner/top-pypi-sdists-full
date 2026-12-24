from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server_whole_move import ConnectedServerWholeMove


T = TypeVar("T", bound="GetConnectedServerWholeMoveResponse200")


@_attrs_define
class GetConnectedServerWholeMoveResponse200:
    """
    Attributes:
        data (ConnectedServerWholeMove | None):
    """

    data: ConnectedServerWholeMove | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.connected_server_whole_move import ConnectedServerWholeMove  # noqa: PLC0415

        data: dict[str, Any] | None
        if isinstance(self.data, ConnectedServerWholeMove):
            data = self.data.to_dict()
        else:
            data = self.data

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

        def _parse_data(data: object) -> ConnectedServerWholeMove | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_0 = ConnectedServerWholeMove.from_dict(data)

                return data_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ConnectedServerWholeMove | None, data)

        data = _parse_data(d.pop("data"))

        get_connected_server_whole_move_response_200 = cls(
            data=data,
        )

        return get_connected_server_whole_move_response_200
