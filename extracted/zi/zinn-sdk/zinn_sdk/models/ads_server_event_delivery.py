from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_server_event_delivery_platform import AdsServerEventDeliveryPlatform
from ..models.ads_server_event_delivery_status import AdsServerEventDeliveryStatus

T = TypeVar("T", bound="AdsServerEventDelivery")


@_attrs_define
class AdsServerEventDelivery:
    """
    Attributes:
        connection_id (UUID):
        platform (AdsServerEventDeliveryPlatform):
        status (AdsServerEventDeliveryStatus):
        reason (str):
        uploaded_at (datetime.datetime | None):
    """

    connection_id: UUID
    platform: AdsServerEventDeliveryPlatform
    status: AdsServerEventDeliveryStatus
    reason: str
    uploaded_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform.value

        status = self.status.value

        reason = self.reason

        uploaded_at: None | str
        if isinstance(self.uploaded_at, datetime.datetime):
            uploaded_at = self.uploaded_at.isoformat()
        else:
            uploaded_at = self.uploaded_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "status": status,
                "reason": reason,
                "uploaded_at": uploaded_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = AdsServerEventDeliveryPlatform(d.pop("platform"))

        status = AdsServerEventDeliveryStatus(d.pop("status"))

        reason = d.pop("reason")

        def _parse_uploaded_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                uploaded_at_type_0 = datetime.datetime.fromisoformat(data)

                return uploaded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        uploaded_at = _parse_uploaded_at(d.pop("uploaded_at"))

        ads_server_event_delivery = cls(
            connection_id=connection_id,
            platform=platform,
            status=status,
            reason=reason,
            uploaded_at=uploaded_at,
        )

        ads_server_event_delivery.additional_properties = d
        return ads_server_event_delivery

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
