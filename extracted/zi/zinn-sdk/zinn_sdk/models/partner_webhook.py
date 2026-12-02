from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_webhook_status import PartnerWebhookStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerWebhook")


@_attrs_define
class PartnerWebhook:
    """
    Attributes:
        id (UUID):
        endpoint (str):
        events (list[str]): The event types this endpoint receives. An empty list means every type we publish, including
            ones added later.
        status (PartnerWebhookStatus): `unverified` until your endpoint answers 2xx to our signed verification POST —
            until then it receives nothing else. `suspended` after 20 consecutive failures.
        verified_at (datetime.datetime | None):
        consecutive_failures (int):
        last_delivery_at (datetime.datetime | None):
        last_failure_at (datetime.datetime | None):
        last_delivery_error (str): Why the last delivery failed, as your endpoint answered it — empty once a delivery
            succeeds. This is the field to read when `status` is `suspended`: the count tells you the endpoint is no longer
            receiving, and this tells you what to fix. Re-subscribing the same endpoint clears it and re-verifies.
        signing_secret (str | Unset): The HMAC key for `X-Zinn-Signature`. Returned ONCE, on creation, and never again —
            we keep only what is needed to sign. Lost it? Subscribe the same endpoint again and you get a new one; the old
            one stops working.
    """

    id: UUID
    endpoint: str
    events: list[str]
    status: PartnerWebhookStatus
    verified_at: datetime.datetime | None
    consecutive_failures: int
    last_delivery_at: datetime.datetime | None
    last_failure_at: datetime.datetime | None
    last_delivery_error: str
    signing_secret: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        endpoint = self.endpoint

        events = self.events

        status = self.status.value

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        consecutive_failures = self.consecutive_failures

        last_delivery_at: None | str
        if isinstance(self.last_delivery_at, datetime.datetime):
            last_delivery_at = self.last_delivery_at.isoformat()
        else:
            last_delivery_at = self.last_delivery_at

        last_failure_at: None | str
        if isinstance(self.last_failure_at, datetime.datetime):
            last_failure_at = self.last_failure_at.isoformat()
        else:
            last_failure_at = self.last_failure_at

        last_delivery_error = self.last_delivery_error

        signing_secret = self.signing_secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "endpoint": endpoint,
                "events": events,
                "status": status,
                "verified_at": verified_at,
                "consecutive_failures": consecutive_failures,
                "last_delivery_at": last_delivery_at,
                "last_failure_at": last_failure_at,
                "last_delivery_error": last_delivery_error,
            }
        )
        if signing_secret is not UNSET:
            field_dict["signing_secret"] = signing_secret

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        endpoint = d.pop("endpoint")

        events = cast(list[str], d.pop("events"))

        status = PartnerWebhookStatus(d.pop("status"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        consecutive_failures = d.pop("consecutive_failures")

        def _parse_last_delivery_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivery_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivery_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_delivery_at = _parse_last_delivery_at(d.pop("last_delivery_at"))

        def _parse_last_failure_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_failure_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_failure_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_failure_at = _parse_last_failure_at(d.pop("last_failure_at"))

        last_delivery_error = d.pop("last_delivery_error")

        signing_secret = d.pop("signing_secret", UNSET)

        partner_webhook = cls(
            id=id,
            endpoint=endpoint,
            events=events,
            status=status,
            verified_at=verified_at,
            consecutive_failures=consecutive_failures,
            last_delivery_at=last_delivery_at,
            last_failure_at=last_failure_at,
            last_delivery_error=last_delivery_error,
            signing_secret=signing_secret,
        )

        partner_webhook.additional_properties = d
        return partner_webhook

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
