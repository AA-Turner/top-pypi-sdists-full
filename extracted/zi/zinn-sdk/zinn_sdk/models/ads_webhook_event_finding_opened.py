from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_webhook_event_finding_opened_version import AdsWebhookEventFindingOpenedVersion
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_webhook_event_finding_opened_finding import AdsWebhookEventFindingOpenedFinding


T = TypeVar("T", bound="AdsWebhookEventFindingOpened")


@_attrs_define
class AdsWebhookEventFindingOpened:
    """`ads.finding.opened` — the audit found something, or a resolved finding became true again.

    Attributes:
        event (str):
        version (AdsWebhookEventFindingOpenedVersion):
        id (UUID): The event id (UUIDv5 — the same moment is the same id).
        occurred_at (datetime.datetime):
        org_id (UUID):
        connection_id (UUID): The ad-account connection (GET /v1/ads/connections).
        finding (AdsWebhookEventFindingOpenedFinding):
        test (bool | Unset): Present and true only on a Test press.
    """

    event: str
    version: AdsWebhookEventFindingOpenedVersion
    id: UUID
    occurred_at: datetime.datetime
    org_id: UUID
    connection_id: UUID
    finding: AdsWebhookEventFindingOpenedFinding
    test: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event = self.event

        version = self.version.value

        id = str(self.id)

        occurred_at = self.occurred_at.isoformat()

        org_id = str(self.org_id)

        connection_id = str(self.connection_id)

        finding = self.finding.to_dict()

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
                "finding": finding,
            }
        )
        if test is not UNSET:
            field_dict["test"] = test

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_webhook_event_finding_opened_finding import AdsWebhookEventFindingOpenedFinding  # noqa: PLC0415

        d = dict(src_dict)
        event = d.pop("event")

        version = AdsWebhookEventFindingOpenedVersion(d.pop("version"))

        id = UUID(d.pop("id"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        org_id = UUID(d.pop("org_id"))

        connection_id = UUID(d.pop("connection_id"))

        finding = AdsWebhookEventFindingOpenedFinding.from_dict(d.pop("finding"))

        test = d.pop("test", UNSET)

        ads_webhook_event_finding_opened = cls(
            event=event,
            version=version,
            id=id,
            occurred_at=occurred_at,
            org_id=org_id,
            connection_id=connection_id,
            finding=finding,
            test=test,
        )

        ads_webhook_event_finding_opened.additional_properties = d
        return ads_webhook_event_finding_opened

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
