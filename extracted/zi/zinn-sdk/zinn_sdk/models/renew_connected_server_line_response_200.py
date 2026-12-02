from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server import ConnectedServer


T = TypeVar("T", bound="RenewConnectedServerLineResponse200")


@_attrs_define
class RenewConnectedServerLineResponse200:
    """
    Attributes:
        data (ConnectedServer): A server the customer runs elsewhere, linked by the connect agent (PANEL-L2).
        install_line (str):
        line_expires_at (datetime.datetime | None):
    """

    data: ConnectedServer
    install_line: str
    line_expires_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        install_line = self.install_line

        line_expires_at: None | str
        if isinstance(self.line_expires_at, datetime.datetime):
            line_expires_at = self.line_expires_at.isoformat()
        else:
            line_expires_at = self.line_expires_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "install_line": install_line,
                "line_expires_at": line_expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server import ConnectedServer  # noqa: PLC0415

        d = dict(src_dict)
        data = ConnectedServer.from_dict(d.pop("data"))

        install_line = d.pop("install_line")

        def _parse_line_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                line_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return line_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        line_expires_at = _parse_line_expires_at(d.pop("line_expires_at"))

        renew_connected_server_line_response_200 = cls(
            data=data,
            install_line=install_line,
            line_expires_at=line_expires_at,
        )

        return renew_connected_server_line_response_200
