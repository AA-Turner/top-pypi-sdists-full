from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminTrialGuardCounts")


@_attrs_define
class AdminTrialGuardCounts:
    """
    Attributes:
        blocked_7d (int):
        flagged_7d (int):
        awaiting_review (int):
        history_orgs (int):
        fingerprints (int):
    """

    blocked_7d: int
    flagged_7d: int
    awaiting_review: int
    history_orgs: int
    fingerprints: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blocked_7d = self.blocked_7d

        flagged_7d = self.flagged_7d

        awaiting_review = self.awaiting_review

        history_orgs = self.history_orgs

        fingerprints = self.fingerprints

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "blocked_7d": blocked_7d,
                "flagged_7d": flagged_7d,
                "awaiting_review": awaiting_review,
                "history_orgs": history_orgs,
                "fingerprints": fingerprints,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked_7d = d.pop("blocked_7d")

        flagged_7d = d.pop("flagged_7d")

        awaiting_review = d.pop("awaiting_review")

        history_orgs = d.pop("history_orgs")

        fingerprints = d.pop("fingerprints")

        admin_trial_guard_counts = cls(
            blocked_7d=blocked_7d,
            flagged_7d=flagged_7d,
            awaiting_review=awaiting_review,
            history_orgs=history_orgs,
            fingerprints=fingerprints,
        )

        admin_trial_guard_counts.additional_properties = d
        return admin_trial_guard_counts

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
