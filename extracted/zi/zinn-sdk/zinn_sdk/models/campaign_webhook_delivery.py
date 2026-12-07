from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_webhook_delivery_status import CampaignWebhookDeliveryStatus

if TYPE_CHECKING:
    from ..models.campaign_webhook_delivery_payload import CampaignWebhookDeliveryPayload


T = TypeVar("T", bound="CampaignWebhookDelivery")


@_attrs_define
class CampaignWebhookDelivery:
    """
    Attributes:
        id (UUID):
        webhook_id (UUID):
        event (str):
        delivery_key (str): Sent as X-Zinn-Delivery; use it to drop duplicates.
        status (CampaignWebhookDeliveryStatus):
        attempts (int):
        response_status (int | None):
        response_snippet (str):
        next_attempt_at (datetime.datetime | None):
        delivered_at (datetime.datetime | None):
        replay_of_id (None | UUID):
        created_at (datetime.datetime):
        payload (CampaignWebhookDeliveryPayload):
    """

    id: UUID
    webhook_id: UUID
    event: str
    delivery_key: str
    status: CampaignWebhookDeliveryStatus
    attempts: int
    response_status: int | None
    response_snippet: str
    next_attempt_at: datetime.datetime | None
    delivered_at: datetime.datetime | None
    replay_of_id: None | UUID
    created_at: datetime.datetime
    payload: CampaignWebhookDeliveryPayload
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        webhook_id = str(self.webhook_id)

        event = self.event

        delivery_key = self.delivery_key

        status = self.status.value

        attempts = self.attempts

        response_status: int | None
        response_status = self.response_status

        response_snippet = self.response_snippet

        next_attempt_at: None | str
        if isinstance(self.next_attempt_at, datetime.datetime):
            next_attempt_at = self.next_attempt_at.isoformat()
        else:
            next_attempt_at = self.next_attempt_at

        delivered_at: None | str
        if isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        replay_of_id: None | str
        if isinstance(self.replay_of_id, UUID):
            replay_of_id = str(self.replay_of_id)
        else:
            replay_of_id = self.replay_of_id

        created_at = self.created_at.isoformat()

        payload = self.payload.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "webhook_id": webhook_id,
                "event": event,
                "delivery_key": delivery_key,
                "status": status,
                "attempts": attempts,
                "response_status": response_status,
                "response_snippet": response_snippet,
                "next_attempt_at": next_attempt_at,
                "delivered_at": delivered_at,
                "replay_of_id": replay_of_id,
                "created_at": created_at,
                "payload": payload,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_webhook_delivery_payload import CampaignWebhookDeliveryPayload  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        webhook_id = UUID(d.pop("webhook_id"))

        event = d.pop("event")

        delivery_key = d.pop("delivery_key")

        status = CampaignWebhookDeliveryStatus(d.pop("status"))

        attempts = d.pop("attempts")

        def _parse_response_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        response_status = _parse_response_status(d.pop("response_status"))

        response_snippet = d.pop("response_snippet")

        def _parse_next_attempt_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_attempt_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_attempt_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_attempt_at = _parse_next_attempt_at(d.pop("next_attempt_at"))

        def _parse_delivered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at"))

        def _parse_replay_of_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replay_of_id_type_0 = UUID(data)

                return replay_of_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        replay_of_id = _parse_replay_of_id(d.pop("replay_of_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        payload = CampaignWebhookDeliveryPayload.from_dict(d.pop("payload"))

        campaign_webhook_delivery = cls(
            id=id,
            webhook_id=webhook_id,
            event=event,
            delivery_key=delivery_key,
            status=status,
            attempts=attempts,
            response_status=response_status,
            response_snippet=response_snippet,
            next_attempt_at=next_attempt_at,
            delivered_at=delivered_at,
            replay_of_id=replay_of_id,
            created_at=created_at,
            payload=payload,
        )

        campaign_webhook_delivery.additional_properties = d
        return campaign_webhook_delivery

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
