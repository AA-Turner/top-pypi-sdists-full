from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_webhook_event_alert_started_version import AdsWebhookEventAlertStartedVersion
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_webhook_event_alert_started_alert import AdsWebhookEventAlertStartedAlert


T = TypeVar("T", bound="AdsWebhookEventAlertStarted")


@_attrs_define
class AdsWebhookEventAlertStarted:
    """`ads.alert.started` — a warning started (tracking stopped, every ad disapproved, the ceiling reached …).

    Attributes:
        event (str):
        version (AdsWebhookEventAlertStartedVersion):
        id (UUID): The event id (UUIDv5 — the same moment is the same id).
        occurred_at (datetime.datetime):
        org_id (UUID):
        connection_id (UUID): The ad-account connection (GET /v1/ads/connections).
        alert (AdsWebhookEventAlertStartedAlert):
        test (bool | Unset): Present and true only on a Test press.
    """

    event: str
    version: AdsWebhookEventAlertStartedVersion
    id: UUID
    occurred_at: datetime.datetime
    org_id: UUID
    connection_id: UUID
    alert: AdsWebhookEventAlertStartedAlert
    test: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event = self.event

        version = self.version.value

        id = str(self.id)

        occurred_at = self.occurred_at.isoformat()

        org_id = str(self.org_id)

        connection_id = str(self.connection_id)

        alert = self.alert.to_dict()

        test = self.test

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event": event,
                "version": version,
                "id": id,
                "occurred_at": occurred_at,
                "org_id": org_id,
                "connection_id": connection_id,
                "alert": alert,
            }
        )
        if test is not UNSET:
            field_dict["test"] = test

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_webhook_event_alert_started_alert import AdsWebhookEventAlertStartedAlert  # noqa: PLC0415

        d = dict(src_dict)
        event = d.pop("event")

        version = AdsWebhookEventAlertStartedVersion(d.pop("version"))

        id = UUID(d.pop("id"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        org_id = UUID(d.pop("org_id"))

        connection_id = UUID(d.pop("connection_id"))

        alert = AdsWebhookEventAlertStartedAlert.from_dict(d.pop("alert"))

        test = d.pop("test", UNSET)

        ads_webhook_event_alert_started = cls(
            event=event,
            version=version,
            id=id,
            occurred_at=occurred_at,
            org_id=org_id,
            connection_id=connection_id,
            alert=alert,
            test=test,
        )

        ads_webhook_event_alert_started.additional_properties = d
        return ads_webhook_event_alert_started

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
