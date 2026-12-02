from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ops_alert_event_kind import OpsAlertEventKind

T = TypeVar("T", bound="OpsAlertEvent")


@_attrs_define
class OpsAlertEvent:
    """One transition of an alert. `notify` transitions (opened, reopened, escalated, resolved) are sent to the operator on
    e-mail and Telegram; `delivered` and `delivery_errors` say what each channel did.

        Attributes:
            id (UUID):
            kind (OpsAlertEventKind):
            severity (str):
            run_url (str):
            note (str):
            at (datetime.datetime):
            notify (bool):
            notified_at (datetime.datetime | None):
            delivered (str): Channels that took it, e.g. `telegram,email`.
            delivery_errors (str):
    """

    id: UUID
    kind: OpsAlertEventKind
    severity: str
    run_url: str
    note: str
    at: datetime.datetime
    notify: bool
    notified_at: datetime.datetime | None
    delivered: str
    delivery_errors: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        severity = self.severity

        run_url = self.run_url

        note = self.note

        at = self.at.isoformat()

        notify = self.notify

        notified_at: None | str
        if isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        delivered = self.delivered

        delivery_errors = self.delivery_errors

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "severity": severity,
                "run_url": run_url,
                "note": note,
                "at": at,
                "notify": notify,
                "notified_at": notified_at,
                "delivered": delivered,
                "delivery_errors": delivery_errors,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = OpsAlertEventKind(d.pop("kind"))

        severity = d.pop("severity")

        run_url = d.pop("run_url")

        note = d.pop("note")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        notify = d.pop("notify")

        def _parse_notified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        notified_at = _parse_notified_at(d.pop("notified_at"))

        delivered = d.pop("delivered")

        delivery_errors = d.pop("delivery_errors")

        ops_alert_event = cls(
            id=id,
            kind=kind,
            severity=severity,
            run_url=run_url,
            note=note,
            at=at,
            notify=notify,
            notified_at=notified_at,
            delivered=delivered,
            delivery_errors=delivery_errors,
        )

        ops_alert_event.additional_properties = d
        return ops_alert_event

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
