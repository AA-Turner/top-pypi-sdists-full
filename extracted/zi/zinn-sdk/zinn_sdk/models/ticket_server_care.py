from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_server_care_mode import TicketServerCareMode

T = TypeVar("T", bound="TicketServerCare")


@_attrs_define
class TicketServerCare:
    """The managed-care state of the server behind a ticket's site (SERVERCARE-r6).

    Attributes:
        server_id (UUID):
        server_label (str):
        mode (TicketServerCareMode): `zinn_managed`: we owe this customer server work. `zinn_managed_paused`: care is
            live but the account is not in good standing, so it resumes by itself when they pay.
    """

    server_id: UUID
    server_label: str
    mode: TicketServerCareMode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        server_label = self.server_label

        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "server_id": server_id,
                "server_label": server_label,
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        server_label = d.pop("server_label")

        mode = TicketServerCareMode(d.pop("mode"))

        ticket_server_care = cls(
            server_id=server_id,
            server_label=server_label,
            mode=mode,
        )

        ticket_server_care.additional_properties = d
        return ticket_server_care

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
