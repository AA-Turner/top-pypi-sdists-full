from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_hub_server_sends_additional_property_not_sending_reason import (
    AdsTrackingHubServerSendsAdditionalPropertyNotSendingReason,
)

if TYPE_CHECKING:
    from ..models.ads_tracking_hub_server_sends_additional_property_last_error_type_0 import (
        AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0,
    )


T = TypeVar("T", bound="AdsTrackingHubServerSendsAdditionalProperty")


@_attrs_define
class AdsTrackingHubServerSendsAdditionalProperty:
    """
    Attributes:
        sending (bool): The key is stored AND can send.
        not_sending_reason (AdsTrackingHubServerSendsAdditionalPropertyNotSendingReason): Why a stored key is not used
            for sending (blank when it sends or is not stored).
        last_sent_at (datetime.datetime | None):
        sent_24h (int): Outcomes this key sent in the last 24 hours.
        last_error (AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0 | None):
        needs_new_key (bool): The network refused this key since it was set; nothing more is sent until it is replaced.
        test_mode (bool): The key sends with a network test code.
        status_url (str): The network's status board ('' when it publishes none).
        keys_url (str): Where the network mints a replacement key.
    """

    sending: bool
    not_sending_reason: AdsTrackingHubServerSendsAdditionalPropertyNotSendingReason
    last_sent_at: datetime.datetime | None
    sent_24h: int
    last_error: AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0 | None
    needs_new_key: bool
    test_mode: bool
    status_url: str
    keys_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_tracking_hub_server_sends_additional_property_last_error_type_0 import (
            AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0,  # noqa: PLC0415
        )

        sending = self.sending

        not_sending_reason = self.not_sending_reason.value

        last_sent_at: None | str
        if isinstance(self.last_sent_at, datetime.datetime):
            last_sent_at = self.last_sent_at.isoformat()
        else:
            last_sent_at = self.last_sent_at

        sent_24h = self.sent_24h

        last_error: dict[str, Any] | None
        if isinstance(self.last_error, AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0):
            last_error = self.last_error.to_dict()
        else:
            last_error = self.last_error

        needs_new_key = self.needs_new_key

        test_mode = self.test_mode

        status_url = self.status_url

        keys_url = self.keys_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sending": sending,
                "not_sending_reason": not_sending_reason,
                "last_sent_at": last_sent_at,
                "sent_24h": sent_24h,
                "last_error": last_error,
                "needs_new_key": needs_new_key,
                "test_mode": test_mode,
                "status_url": status_url,
                "keys_url": keys_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_hub_server_sends_additional_property_last_error_type_0 import (
            AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        sending = d.pop("sending")

        not_sending_reason = AdsTrackingHubServerSendsAdditionalPropertyNotSendingReason(d.pop("not_sending_reason"))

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

        sent_24h = d.pop("sent_24h")

        def _parse_last_error(data: object) -> AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_error_type_0 = AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0.from_dict(data)

                return last_error_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0 | None, data)

        last_error = _parse_last_error(d.pop("last_error"))

        needs_new_key = d.pop("needs_new_key")

        test_mode = d.pop("test_mode")

        status_url = d.pop("status_url")

        keys_url = d.pop("keys_url")

        ads_tracking_hub_server_sends_additional_property = cls(
            sending=sending,
            not_sending_reason=not_sending_reason,
            last_sent_at=last_sent_at,
            sent_24h=sent_24h,
            last_error=last_error,
            needs_new_key=needs_new_key,
            test_mode=test_mode,
            status_url=status_url,
            keys_url=keys_url,
        )

        ads_tracking_hub_server_sends_additional_property.additional_properties = d
        return ads_tracking_hub_server_sends_additional_property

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
