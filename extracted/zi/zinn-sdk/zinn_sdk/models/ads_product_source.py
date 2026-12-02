from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_product_source_region import AdsProductSourceRegion
from ..models.ads_product_source_vendor import AdsProductSourceVendor

if TYPE_CHECKING:
    from ..models.ads_product_source_events import AdsProductSourceEvents
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsProductSource")


@_attrs_define
class AdsProductSource:
    """A connected product analytics project (za-190). The API key is never returned.

    Attributes:
        id (UUID):
        connection_id (UUID):
        vendor (AdsProductSourceVendor):
        region (AdsProductSourceRegion):
        project_id (str):
        has_key (bool):
        enabled (bool):
        events (AdsProductSourceEvents): The customer's event name per stage (`""` = not tracked).
        active_event (str): The event that proves a person is still using the product (retention).
        value_property (str): The event property carrying the upgrade value.
        currency (str):
        cursor_at (datetime.datetime | None):
        last_attempted_at (datetime.datetime | None):
        last_synced_at (datetime.datetime | None):
        last_failure (str): The stored failure class of the last sync, `""` when it worked.
        failure (None | VendorFailure):
        events_read (int):
        created_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    vendor: AdsProductSourceVendor
    region: AdsProductSourceRegion
    project_id: str
    has_key: bool
    enabled: bool
    events: AdsProductSourceEvents
    active_event: str
    value_property: str
    currency: str
    cursor_at: datetime.datetime | None
    last_attempted_at: datetime.datetime | None
    last_synced_at: datetime.datetime | None
    last_failure: str
    failure: None | VendorFailure
    events_read: int
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        id = str(self.id)

        connection_id = str(self.connection_id)

        vendor = self.vendor.value

        region = self.region.value

        project_id = self.project_id

        has_key = self.has_key

        enabled = self.enabled

        events = self.events.to_dict()

        active_event = self.active_event

        value_property = self.value_property

        currency = self.currency

        cursor_at: None | str
        if isinstance(self.cursor_at, datetime.datetime):
            cursor_at = self.cursor_at.isoformat()
        else:
            cursor_at = self.cursor_at

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_failure = self.last_failure

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        events_read = self.events_read

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "vendor": vendor,
                "region": region,
                "project_id": project_id,
                "has_key": has_key,
                "enabled": enabled,
                "events": events,
                "active_event": active_event,
                "value_property": value_property,
                "currency": currency,
                "cursor_at": cursor_at,
                "last_attempted_at": last_attempted_at,
                "last_synced_at": last_synced_at,
                "last_failure": last_failure,
                "failure": failure,
                "events_read": events_read,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_product_source_events import AdsProductSourceEvents  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        vendor = AdsProductSourceVendor(d.pop("vendor"))

        region = AdsProductSourceRegion(d.pop("region"))

        project_id = d.pop("project_id")

        has_key = d.pop("has_key")

        enabled = d.pop("enabled")

        events = AdsProductSourceEvents.from_dict(d.pop("events"))

        active_event = d.pop("active_event")

        value_property = d.pop("value_property")

        currency = d.pop("currency")

        def _parse_cursor_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cursor_at_type_0 = datetime.datetime.fromisoformat(data)

                return cursor_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        cursor_at = _parse_cursor_at(d.pop("cursor_at"))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        last_failure = d.pop("last_failure")

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = VendorFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        events_read = d.pop("events_read")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        ads_product_source = cls(
            id=id,
            connection_id=connection_id,
            vendor=vendor,
            region=region,
            project_id=project_id,
            has_key=has_key,
            enabled=enabled,
            events=events,
            active_event=active_event,
            value_property=value_property,
            currency=currency,
            cursor_at=cursor_at,
            last_attempted_at=last_attempted_at,
            last_synced_at=last_synced_at,
            last_failure=last_failure,
            failure=failure,
            events_read=events_read,
            created_at=created_at,
        )

        ads_product_source.additional_properties = d
        return ads_product_source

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
