from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_inbound_request_payload import BoardInboundRequestPayload


T = TypeVar("T", bound="BoardInboundRequest")


@_attrs_define
class BoardInboundRequest:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        endpoint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        accepted (bool):
        created_at (datetime.datetime):
        reason (str | Unset):
        payload (BoardInboundRequestPayload | Unset): The condition values this request produced.
        payload_bytes (int | Unset):
        truncated (bool | Unset):
        rules_fired (int | Unset):
    """

    id: UUID
    endpoint_id: UUID
    accepted: bool
    created_at: datetime.datetime
    reason: str | Unset = UNSET
    payload: BoardInboundRequestPayload | Unset = UNSET
    payload_bytes: int | Unset = UNSET
    truncated: bool | Unset = UNSET
    rules_fired: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        endpoint_id = str(self.endpoint_id)

        accepted = self.accepted

        created_at = self.created_at.isoformat()

        reason = self.reason

        payload: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payload, Unset):
            payload = self.payload.to_dict()

        payload_bytes = self.payload_bytes

        truncated = self.truncated

        rules_fired = self.rules_fired

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "endpoint_id": endpoint_id,
                "accepted": accepted,
                "created_at": created_at,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if payload is not UNSET:
            field_dict["payload"] = payload
        if payload_bytes is not UNSET:
            field_dict["payload_bytes"] = payload_bytes
        if truncated is not UNSET:
            field_dict["truncated"] = truncated
        if rules_fired is not UNSET:
            field_dict["rules_fired"] = rules_fired

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_inbound_request_payload import BoardInboundRequestPayload  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        endpoint_id = UUID(d.pop("endpoint_id"))

        accepted = d.pop("accepted")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        reason = d.pop("reason", UNSET)

        _payload = d.pop("payload", UNSET)
        payload: BoardInboundRequestPayload | Unset
        if isinstance(_payload, Unset):
            payload = UNSET
        else:
            payload = BoardInboundRequestPayload.from_dict(_payload)

        payload_bytes = d.pop("payload_bytes", UNSET)

        truncated = d.pop("truncated", UNSET)

        rules_fired = d.pop("rules_fired", UNSET)

        board_inbound_request = cls(
            id=id,
            endpoint_id=endpoint_id,
            accepted=accepted,
            created_at=created_at,
            reason=reason,
            payload=payload,
            payload_bytes=payload_bytes,
            truncated=truncated,
            rules_fired=rules_fired,
        )

        board_inbound_request.additional_properties = d
        return board_inbound_request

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
