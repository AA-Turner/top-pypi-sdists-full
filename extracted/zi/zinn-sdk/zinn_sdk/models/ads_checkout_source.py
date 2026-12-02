from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_checkout_source_provider import AdsCheckoutSourceProvider

T = TypeVar("T", bound="AdsCheckoutSource")


@_attrs_define
class AdsCheckoutSource:
    """One checkout provider sending its sales, trials and refunds to this ad account by signed webhook (docs/1006 §22).
    The signing secret is write-only and lives only in Vault.

        Attributes:
            id (UUID):
            connection_id (UUID):
            provider (AdsCheckoutSourceProvider):
            label (str):
            test_mode (bool): true = only the provider's test / sandbox events count; false = only live ones.
            enabled (bool):
            has_secret (bool): Whether the provider's signing secret has been given (it is never returned).
            webhook_url (str): The URL to paste into the provider.
            created_at (datetime.datetime):
            last_delivery_at (datetime.datetime | None):
            last_delivery_note (str): What the last delivery was: received, ignored, otherMode, noSignature, badSignature,
                staleTimestamp, badTimestamp, noSecret, vaultUnavailable (empty = none yet).
            deliveries (int):
            outcomes (int): Outcomes created from this source.
    """

    id: UUID
    connection_id: UUID
    provider: AdsCheckoutSourceProvider
    label: str
    test_mode: bool
    enabled: bool
    has_secret: bool
    webhook_url: str
    created_at: datetime.datetime
    last_delivery_at: datetime.datetime | None
    last_delivery_note: str
    deliveries: int
    outcomes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        provider = self.provider.value

        label = self.label

        test_mode = self.test_mode

        enabled = self.enabled

        has_secret = self.has_secret

        webhook_url = self.webhook_url

        created_at = self.created_at.isoformat()

        last_delivery_at: None | str
        if isinstance(self.last_delivery_at, datetime.datetime):
            last_delivery_at = self.last_delivery_at.isoformat()
        else:
            last_delivery_at = self.last_delivery_at

        last_delivery_note = self.last_delivery_note

        deliveries = self.deliveries

        outcomes = self.outcomes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "provider": provider,
                "label": label,
                "test_mode": test_mode,
                "enabled": enabled,
                "has_secret": has_secret,
                "webhook_url": webhook_url,
                "created_at": created_at,
                "last_delivery_at": last_delivery_at,
                "last_delivery_note": last_delivery_note,
                "deliveries": deliveries,
                "outcomes": outcomes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        provider = AdsCheckoutSourceProvider(d.pop("provider"))

        label = d.pop("label")

        test_mode = d.pop("test_mode")

        enabled = d.pop("enabled")

        has_secret = d.pop("has_secret")

        webhook_url = d.pop("webhook_url")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        last_delivery_note = d.pop("last_delivery_note")

        deliveries = d.pop("deliveries")

        outcomes = d.pop("outcomes")

        ads_checkout_source = cls(
            id=id,
            connection_id=connection_id,
            provider=provider,
            label=label,
            test_mode=test_mode,
            enabled=enabled,
            has_secret=has_secret,
            webhook_url=webhook_url,
            created_at=created_at,
            last_delivery_at=last_delivery_at,
            last_delivery_note=last_delivery_note,
            deliveries=deliveries,
            outcomes=outcomes,
        )

        ads_checkout_source.additional_properties = d
        return ads_checkout_source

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
