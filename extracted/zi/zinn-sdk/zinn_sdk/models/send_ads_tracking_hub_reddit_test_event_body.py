from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.send_ads_tracking_hub_reddit_test_event_body_kind import SendAdsTrackingHubRedditTestEventBodyKind

T = TypeVar("T", bound="SendAdsTrackingHubRedditTestEventBody")


@_attrs_define
class SendAdsTrackingHubRedditTestEventBody:
    """
    Attributes:
        kind (SendAdsTrackingHubRedditTestEventBodyKind):
    """

    kind: SendAdsTrackingHubRedditTestEventBodyKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SendAdsTrackingHubRedditTestEventBodyKind(d.pop("kind"))

        send_ads_tracking_hub_reddit_test_event_body = cls(
            kind=kind,
        )

        send_ads_tracking_hub_reddit_test_event_body.additional_properties = d
        return send_ads_tracking_hub_reddit_test_event_body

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
