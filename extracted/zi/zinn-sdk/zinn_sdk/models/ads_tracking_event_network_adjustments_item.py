from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_event_network_adjustments_item_kind import AdsTrackingEventNetworkAdjustmentsItemKind
from ..models.ads_tracking_event_network_adjustments_item_status import AdsTrackingEventNetworkAdjustmentsItemStatus

T = TypeVar("T", bound="AdsTrackingEventNetworkAdjustmentsItem")


@_attrs_define
class AdsTrackingEventNetworkAdjustmentsItem:
    """
    Attributes:
        kind (AdsTrackingEventNetworkAdjustmentsItemKind):
        status (AdsTrackingEventNetworkAdjustmentsItemStatus):
        reason (str):
        value_minor (int | None):
        currency (str):
        sent_at (datetime.datetime | None):
    """

    kind: AdsTrackingEventNetworkAdjustmentsItemKind
    status: AdsTrackingEventNetworkAdjustmentsItemStatus
    reason: str
    value_minor: int | None
    currency: str
    sent_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        status = self.status.value

        reason = self.reason

        value_minor: int | None
        value_minor = self.value_minor

        currency = self.currency

        sent_at: None | str
        if isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
                "reason": reason,
                "value_minor": value_minor,
                "currency": currency,
                "sent_at": sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsTrackingEventNetworkAdjustmentsItemKind(d.pop("kind"))

        status = AdsTrackingEventNetworkAdjustmentsItemStatus(d.pop("status"))

        reason = d.pop("reason")

        def _parse_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value_minor = _parse_value_minor(d.pop("value_minor"))

        currency = d.pop("currency")

        def _parse_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sent_at = _parse_sent_at(d.pop("sent_at"))

        ads_tracking_event_network_adjustments_item = cls(
            kind=kind,
            status=status,
            reason=reason,
            value_minor=value_minor,
            currency=currency,
            sent_at=sent_at,
        )

        ads_tracking_event_network_adjustments_item.additional_properties = d
        return ads_tracking_event_network_adjustments_item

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
