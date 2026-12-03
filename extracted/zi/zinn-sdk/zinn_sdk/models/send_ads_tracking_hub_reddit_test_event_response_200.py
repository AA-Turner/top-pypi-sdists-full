from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.send_ads_tracking_hub_reddit_test_event_response_200_kind import (
    SendAdsTrackingHubRedditTestEventResponse200Kind,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="SendAdsTrackingHubRedditTestEventResponse200")


@_attrs_define
class SendAdsTrackingHubRedditTestEventResponse200:
    """
    Attributes:
        sent (bool):
        reason (str): Blank when sent; else noTagId / noPixel / noKey / noTestId, or the failure class.
        conversion_id (str | Unset):
        kind (SendAdsTrackingHubRedditTestEventResponse200Kind | Unset):
    """

    sent: bool
    reason: str
    conversion_id: str | Unset = UNSET
    kind: SendAdsTrackingHubRedditTestEventResponse200Kind | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sent = self.sent

        reason = self.reason

        conversion_id = self.conversion_id

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sent": sent,
                "reason": reason,
            }
        )
        if conversion_id is not UNSET:
            field_dict["conversion_id"] = conversion_id
        if kind is not UNSET:
            field_dict["kind"] = kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sent = d.pop("sent")

        reason = d.pop("reason")

        conversion_id = d.pop("conversion_id", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: SendAdsTrackingHubRedditTestEventResponse200Kind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = SendAdsTrackingHubRedditTestEventResponse200Kind(_kind)

        send_ads_tracking_hub_reddit_test_event_response_200 = cls(
            sent=sent,
            reason=reason,
            conversion_id=conversion_id,
            kind=kind,
        )

        send_ads_tracking_hub_reddit_test_event_response_200.additional_properties = d
        return send_ads_tracking_hub_reddit_test_event_response_200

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
