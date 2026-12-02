from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_webhook_delivery_status import BoardWebhookDeliveryStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_webhook_delivery_payload import BoardWebhookDeliveryPayload


T = TypeVar("T", bound="BoardWebhookDelivery")


@_attrs_define
class BoardWebhookDelivery:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        event (str):
        delivery_key (str): Sent as `X-Zinn-Delivery`, so the receiver can dedupe too.
        status (BoardWebhookDeliveryStatus):
        attempts (int):
        created_at (datetime.datetime):
        payload (BoardWebhookDeliveryPayload | Unset): The body exactly as it was signed and sent.
        response_status (int | None | Unset):
        response_snippet (str | Unset): The first 500 bytes your endpoint answered with. When it answered but sent no
            body, the status we observed; when we could not reach it, or the fault was ours, authored copy saying so. Never
            text from an exception inside our own code — a bug of ours must not be shown to you as evidence about your
            endpoint.
        next_attempt_at (datetime.datetime | None | Unset):
        delivered_at (datetime.datetime | None | Unset):
        replay_of_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    id: UUID
    subscription_id: UUID
    event: str
    delivery_key: str
    status: BoardWebhookDeliveryStatus
    attempts: int
    created_at: datetime.datetime
    payload: BoardWebhookDeliveryPayload | Unset = UNSET
    response_status: int | None | Unset = UNSET
    response_snippet: str | Unset = UNSET
    next_attempt_at: datetime.datetime | None | Unset = UNSET
    delivered_at: datetime.datetime | None | Unset = UNSET
    replay_of_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        subscription_id = str(self.subscription_id)

        event = self.event

        delivery_key = self.delivery_key

        status = self.status.value

        attempts = self.attempts

        created_at = self.created_at.isoformat()

        payload: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payload, Unset):
            payload = self.payload.to_dict()

        response_status: int | None | Unset
        if isinstance(self.response_status, Unset):
            response_status = UNSET
        else:
            response_status = self.response_status

        response_snippet = self.response_snippet

        next_attempt_at: None | str | Unset
        if isinstance(self.next_attempt_at, Unset):
            next_attempt_at = UNSET
        elif isinstance(self.next_attempt_at, datetime.datetime):
            next_attempt_at = self.next_attempt_at.isoformat()
        else:
            next_attempt_at = self.next_attempt_at

        delivered_at: None | str | Unset
        if isinstance(self.delivered_at, Unset):
            delivered_at = UNSET
        elif isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        replay_of_id: str | Unset = UNSET
        if not isinstance(self.replay_of_id, Unset):
            replay_of_id = str(self.replay_of_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "subscription_id": subscription_id,
                "event": event,
                "delivery_key": delivery_key,
                "status": status,
                "attempts": attempts,
                "created_at": created_at,
            }
        )
        if payload is not UNSET:
            field_dict["payload"] = payload
        if response_status is not UNSET:
            field_dict["response_status"] = response_status
        if response_snippet is not UNSET:
            field_dict["response_snippet"] = response_snippet
        if next_attempt_at is not UNSET:
            field_dict["next_attempt_at"] = next_attempt_at
        if delivered_at is not UNSET:
            field_dict["delivered_at"] = delivered_at
        if replay_of_id is not UNSET:
            field_dict["replay_of_id"] = replay_of_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_webhook_delivery_payload import BoardWebhookDeliveryPayload  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        subscription_id = UUID(d.pop("subscription_id"))

        event = d.pop("event")

        delivery_key = d.pop("delivery_key")

        status = BoardWebhookDeliveryStatus(d.pop("status"))

        attempts = d.pop("attempts")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        _payload = d.pop("payload", UNSET)
        payload: BoardWebhookDeliveryPayload | Unset
        if isinstance(_payload, Unset):
            payload = UNSET
        else:
            payload = BoardWebhookDeliveryPayload.from_dict(_payload)

        def _parse_response_status(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        response_status = _parse_response_status(d.pop("response_status", UNSET))

        response_snippet = d.pop("response_snippet", UNSET)

        def _parse_next_attempt_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_attempt_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_attempt_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_attempt_at = _parse_next_attempt_at(d.pop("next_attempt_at", UNSET))

        def _parse_delivered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at", UNSET))

        _replay_of_id = d.pop("replay_of_id", UNSET)
        replay_of_id: UUID | Unset
        if isinstance(_replay_of_id, Unset):
            replay_of_id = UNSET
        else:
            replay_of_id = UUID(_replay_of_id)

        board_webhook_delivery = cls(
            id=id,
            subscription_id=subscription_id,
            event=event,
            delivery_key=delivery_key,
            status=status,
            attempts=attempts,
            created_at=created_at,
            payload=payload,
            response_status=response_status,
            response_snippet=response_snippet,
            next_attempt_at=next_attempt_at,
            delivered_at=delivered_at,
            replay_of_id=replay_of_id,
        )

        board_webhook_delivery.additional_properties = d
        return board_webhook_delivery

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
