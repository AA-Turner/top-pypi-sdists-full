from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_webhook_events_item import CampaignWebhookEventsItem
from ..models.campaign_webhook_status import CampaignWebhookStatus

T = TypeVar("T", bound="CampaignWebhookWithSecret")


@_attrs_define
class CampaignWebhookWithSecret:
    """
    Attributes:
        id (UUID):
        name (str):
        url (str):
        events (list[CampaignWebhookEventsItem]):
        status (CampaignWebhookStatus): suspended = we stopped after repeated failures; resume by setting enabled.
        has_secret (bool):
        consecutive_failures (int):
        suspended_at (datetime.datetime | None):
        last_delivered_at (datetime.datetime | None):
        last_failed_at (datetime.datetime | None):
        created_at (datetime.datetime):
        secret (str): The signing secret; shown only now.
    """

    id: UUID
    name: str
    url: str
    events: list[CampaignWebhookEventsItem]
    status: CampaignWebhookStatus
    has_secret: bool
    consecutive_failures: int
    suspended_at: datetime.datetime | None
    last_delivered_at: datetime.datetime | None
    last_failed_at: datetime.datetime | None
    created_at: datetime.datetime
    secret: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        url = self.url

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.value
            events.append(events_item)

        status = self.status.value

        has_secret = self.has_secret

        consecutive_failures = self.consecutive_failures

        suspended_at: None | str
        if isinstance(self.suspended_at, datetime.datetime):
            suspended_at = self.suspended_at.isoformat()
        else:
            suspended_at = self.suspended_at

        last_delivered_at: None | str
        if isinstance(self.last_delivered_at, datetime.datetime):
            last_delivered_at = self.last_delivered_at.isoformat()
        else:
            last_delivered_at = self.last_delivered_at

        last_failed_at: None | str
        if isinstance(self.last_failed_at, datetime.datetime):
            last_failed_at = self.last_failed_at.isoformat()
        else:
            last_failed_at = self.last_failed_at

        created_at = self.created_at.isoformat()

        secret = self.secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "url": url,
                "events": events,
                "status": status,
                "has_secret": has_secret,
                "consecutive_failures": consecutive_failures,
                "suspended_at": suspended_at,
                "last_delivered_at": last_delivered_at,
                "last_failed_at": last_failed_at,
                "created_at": created_at,
                "secret": secret,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        url = d.pop("url")

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = CampaignWebhookEventsItem(events_item_data)

            events.append(events_item)

        status = CampaignWebhookStatus(d.pop("status"))

        has_secret = d.pop("has_secret")

        consecutive_failures = d.pop("consecutive_failures")

        def _parse_suspended_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        suspended_at = _parse_suspended_at(d.pop("suspended_at"))

        def _parse_last_delivered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_delivered_at = _parse_last_delivered_at(d.pop("last_delivered_at"))

        def _parse_last_failed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_failed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_failed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_failed_at = _parse_last_failed_at(d.pop("last_failed_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        secret = d.pop("secret")

        campaign_webhook_with_secret = cls(
            id=id,
            name=name,
            url=url,
            events=events,
            status=status,
            has_secret=has_secret,
            consecutive_failures=consecutive_failures,
            suspended_at=suspended_at,
            last_delivered_at=last_delivered_at,
            last_failed_at=last_failed_at,
            created_at=created_at,
            secret=secret,
        )

        campaign_webhook_with_secret.additional_properties = d
        return campaign_webhook_with_secret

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
