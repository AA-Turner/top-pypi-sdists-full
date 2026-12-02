from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsWebhookEventAlertStartedAlert")


@_attrs_define
class AdsWebhookEventAlertStartedAlert:
    """
    Attributes:
        finding_id (UUID):
        key (str):
        line (str): The warning in English (the customer's screen words it in their language).
        critical (bool):
        first_seen_at (datetime.datetime | None):
    """

    finding_id: UUID
    key: str
    line: str
    critical: bool
    first_seen_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        finding_id = str(self.finding_id)

        key = self.key

        line = self.line

        critical = self.critical

        first_seen_at: None | str
        if isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "finding_id": finding_id,
                "key": key,
                "line": line,
                "critical": critical,
                "first_seen_at": first_seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        finding_id = UUID(d.pop("finding_id"))

        key = d.pop("key")

        line = d.pop("line")

        critical = d.pop("critical")

        def _parse_first_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at"))

        ads_webhook_event_alert_started_alert = cls(
            finding_id=finding_id,
            key=key,
            line=line,
            critical=critical,
            first_seen_at=first_seen_at,
        )

        ads_webhook_event_alert_started_alert.additional_properties = d
        return ads_webhook_event_alert_started_alert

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
