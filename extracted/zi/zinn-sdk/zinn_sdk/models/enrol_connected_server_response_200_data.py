from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.enrol_connected_server_response_200_data_mode import EnrolConnectedServerResponse200DataMode

T = TypeVar("T", bound="EnrolConnectedServerResponse200Data")


@_attrs_define
class EnrolConnectedServerResponse200Data:
    """
    Attributes:
        agent_token (str):
        server_id (UUID):
        mode (EnrolConnectedServerResponse200DataMode):
        report_every_seconds (int):
    """

    agent_token: str
    server_id: UUID
    mode: EnrolConnectedServerResponse200DataMode
    report_every_seconds: int

    def to_dict(self) -> dict[str, Any]:
        agent_token = self.agent_token

        server_id = str(self.server_id)

        mode = self.mode.value

        report_every_seconds = self.report_every_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "agent_token": agent_token,
                "server_id": server_id,
                "mode": mode,
                "report_every_seconds": report_every_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        agent_token = d.pop("agent_token")

        server_id = UUID(d.pop("server_id"))

        mode = EnrolConnectedServerResponse200DataMode(d.pop("mode"))

        report_every_seconds = d.pop("report_every_seconds")

        enrol_connected_server_response_200_data = cls(
            agent_token=agent_token,
            server_id=server_id,
            mode=mode,
            report_every_seconds=report_every_seconds,
        )

        return enrol_connected_server_response_200_data
