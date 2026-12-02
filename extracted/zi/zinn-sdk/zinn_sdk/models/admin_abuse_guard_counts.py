from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAbuseGuardCounts")


@_attrs_define
class AdminAbuseGuardCounts:
    """
    Attributes:
        active_bans (int | Unset):
        refused_7d (int | Unset):
        locked_7d (int | Unset):
        flagged_7d (int | Unset):
        awaiting_review (int | Unset):
    """

    active_bans: int | Unset = UNSET
    refused_7d: int | Unset = UNSET
    locked_7d: int | Unset = UNSET
    flagged_7d: int | Unset = UNSET
    awaiting_review: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        active_bans = self.active_bans

        refused_7d = self.refused_7d

        locked_7d = self.locked_7d

        flagged_7d = self.flagged_7d

        awaiting_review = self.awaiting_review

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if active_bans is not UNSET:
            field_dict["active_bans"] = active_bans
        if refused_7d is not UNSET:
            field_dict["refused_7d"] = refused_7d
        if locked_7d is not UNSET:
            field_dict["locked_7d"] = locked_7d
        if flagged_7d is not UNSET:
            field_dict["flagged_7d"] = flagged_7d
        if awaiting_review is not UNSET:
            field_dict["awaiting_review"] = awaiting_review

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active_bans = d.pop("active_bans", UNSET)

        refused_7d = d.pop("refused_7d", UNSET)

        locked_7d = d.pop("locked_7d", UNSET)

        flagged_7d = d.pop("flagged_7d", UNSET)

        awaiting_review = d.pop("awaiting_review", UNSET)

        admin_abuse_guard_counts = cls(
            active_bans=active_bans,
            refused_7d=refused_7d,
            locked_7d=locked_7d,
            flagged_7d=flagged_7d,
            awaiting_review=awaiting_review,
        )

        admin_abuse_guard_counts.additional_properties = d
        return admin_abuse_guard_counts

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
