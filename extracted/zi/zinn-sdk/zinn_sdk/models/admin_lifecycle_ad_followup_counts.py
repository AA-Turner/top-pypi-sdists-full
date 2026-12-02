from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminLifecycleAdFollowupCounts")


@_attrs_define
class AdminLifecycleAdFollowupCounts:
    """
    Attributes:
        enrolled (int):
        followed_up (int): Sent at least one step.
        trial_started (int):
        purchased (int):
        unsubscribed (int):
    """

    enrolled: int
    followed_up: int
    trial_started: int
    purchased: int
    unsubscribed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enrolled = self.enrolled

        followed_up = self.followed_up

        trial_started = self.trial_started

        purchased = self.purchased

        unsubscribed = self.unsubscribed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enrolled": enrolled,
                "followed_up": followed_up,
                "trial_started": trial_started,
                "purchased": purchased,
                "unsubscribed": unsubscribed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enrolled = d.pop("enrolled")

        followed_up = d.pop("followed_up")

        trial_started = d.pop("trial_started")

        purchased = d.pop("purchased")

        unsubscribed = d.pop("unsubscribed")

        admin_lifecycle_ad_followup_counts = cls(
            enrolled=enrolled,
            followed_up=followed_up,
            trial_started=trial_started,
            purchased=purchased,
            unsubscribed=unsubscribed,
        )

        admin_lifecycle_ad_followup_counts.additional_properties = d
        return admin_lifecycle_ad_followup_counts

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
