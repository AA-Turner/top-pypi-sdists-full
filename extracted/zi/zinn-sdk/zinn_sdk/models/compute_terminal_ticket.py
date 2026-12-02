from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTerminalTicket")


@_attrs_define
class ComputeTerminalTicket:
    """⛔⛔ `ticket` is a credential — single use, sixty seconds.

    Attributes:
        ticket (str):
        path (str): The gateway path on this API's host — connect to `wss://<host><path>`.
        expires_at (int): Unix seconds.
        host (str): The machine address the gateway will connect to.
        username (str):
    """

    ticket: str
    path: str
    expires_at: int
    host: str
    username: str

    def to_dict(self) -> dict[str, Any]:
        ticket = self.ticket

        path = self.path

        expires_at = self.expires_at

        host = self.host

        username = self.username

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ticket": ticket,
                "path": path,
                "expires_at": expires_at,
                "host": host,
                "username": username,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticket = d.pop("ticket")

        path = d.pop("path")

        expires_at = d.pop("expires_at")

        host = d.pop("host")

        username = d.pop("username")

        compute_terminal_ticket = cls(
            ticket=ticket,
            path=path,
            expires_at=expires_at,
            host=host,
            username=username,
        )

        return compute_terminal_ticket
