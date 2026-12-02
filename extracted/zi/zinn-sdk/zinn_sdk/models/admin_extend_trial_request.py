from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminExtendTrialRequest")


@_attrs_define
class AdminExtendTrialRequest:
    """
    Attributes:
        days (int): Days to extend the trial by.
        trial_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (str | Unset):
    """

    days: int
    trial_id: UUID | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        trial_id: str | Unset = UNSET
        if not isinstance(self.trial_id, Unset):
            trial_id = str(self.trial_id)

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
            }
        )
        if trial_id is not UNSET:
            field_dict["trial_id"] = trial_id
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        days = d.pop("days")

        _trial_id = d.pop("trial_id", UNSET)
        trial_id: UUID | Unset
        if isinstance(_trial_id, Unset):
            trial_id = UNSET
        else:
            trial_id = UUID(_trial_id)

        reason = d.pop("reason", UNSET)

        admin_extend_trial_request = cls(
            days=days,
            trial_id=trial_id,
            reason=reason,
        )

        admin_extend_trial_request.additional_properties = d
        return admin_extend_trial_request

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
