from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_chat_channel_alerts_item import AdsChatChannelAlertsItem
from ..models.ads_chat_channel_kind import AdsChatChannelKind
from ..models.ads_chat_channel_last_failure import AdsChatChannelLastFailure
from ..models.ads_chat_channel_last_status import AdsChatChannelLastStatus

T = TypeVar("T", bound="AdsChatChannel")


@_attrs_define
class AdsChatChannel:
    """A Slack or Microsoft Teams channel the organisation's Zinn® Ads alerts go to (za-198).

    Attributes:
        id (UUID):
        kind (AdsChatChannelKind):
        label (str):
        hint (str): The webhook's host only — never the URL.
        alerts (list[AdsChatChannelAlertsItem]):
        enabled (bool):
        last_status (AdsChatChannelLastStatus):
        last_failure (AdsChatChannelLastFailure):
        last_sent_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    kind: AdsChatChannelKind
    label: str
    hint: str
    alerts: list[AdsChatChannelAlertsItem]
    enabled: bool
    last_status: AdsChatChannelLastStatus
    last_failure: AdsChatChannelLastFailure
    last_sent_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        label = self.label

        hint = self.hint

        alerts = []
        for alerts_item_data in self.alerts:
            alerts_item = alerts_item_data.value
            alerts.append(alerts_item)

        enabled = self.enabled

        last_status = self.last_status.value

        last_failure = self.last_failure.value

        last_sent_at: None | str
        if isinstance(self.last_sent_at, datetime.datetime):
            last_sent_at = self.last_sent_at.isoformat()
        else:
            last_sent_at = self.last_sent_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "label": label,
                "hint": hint,
                "alerts": alerts,
                "enabled": enabled,
                "last_status": last_status,
                "last_failure": last_failure,
                "last_sent_at": last_sent_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AdsChatChannelKind(d.pop("kind"))

        label = d.pop("label")

        hint = d.pop("hint")

        alerts = []
        _alerts = d.pop("alerts")
        for alerts_item_data in _alerts:
            alerts_item = AdsChatChannelAlertsItem(alerts_item_data)

            alerts.append(alerts_item)

        enabled = d.pop("enabled")

        last_status = AdsChatChannelLastStatus(d.pop("last_status"))

        last_failure = AdsChatChannelLastFailure(d.pop("last_failure"))

        def _parse_last_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_sent_at = _parse_last_sent_at(d.pop("last_sent_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        ads_chat_channel = cls(
            id=id,
            kind=kind,
            label=label,
            hint=hint,
            alerts=alerts,
            enabled=enabled,
            last_status=last_status,
            last_failure=last_failure,
            last_sent_at=last_sent_at,
            created_at=created_at,
        )

        ads_chat_channel.additional_properties = d
        return ads_chat_channel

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
