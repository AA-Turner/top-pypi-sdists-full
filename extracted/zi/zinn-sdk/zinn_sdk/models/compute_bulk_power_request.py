from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_bulk_power_request_action import ComputeBulkPowerRequestAction

T = TypeVar("T", bound="ComputeBulkPowerRequest")


@_attrs_define
class ComputeBulkPowerRequest:
    """
    Attributes:
        action (ComputeBulkPowerRequestAction):
        server_ids (list[UUID]):
    """

    action: ComputeBulkPowerRequestAction
    server_ids: list[UUID]

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        server_ids = []
        for server_ids_item_data in self.server_ids:
            server_ids_item = str(server_ids_item_data)
            server_ids.append(server_ids_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "server_ids": server_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ComputeBulkPowerRequestAction(d.pop("action"))

        server_ids = []
        _server_ids = d.pop("server_ids")
        for server_ids_item_data in _server_ids:
            server_ids_item = UUID(server_ids_item_data)

            server_ids.append(server_ids_item)

        compute_bulk_power_request = cls(
            action=action,
            server_ids=server_ids,
        )

        return compute_bulk_power_request
