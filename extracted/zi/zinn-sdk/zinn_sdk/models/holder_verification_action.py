from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.holder_verification_action_holder_kind import HolderVerificationActionHolderKind
from ..models.holder_verification_action_outcome import HolderVerificationActionOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="HolderVerificationAction")


@_attrs_define
class HolderVerificationAction:
    """
    Attributes:
        deadline_at (datetime.datetime | Unset):
        holder_kind (HolderVerificationActionHolderKind | Unset):
        message (str | Unset):
        outcome (HolderVerificationActionOutcome | Unset):
        note (str | Unset):
    """

    deadline_at: datetime.datetime | Unset = UNSET
    holder_kind: HolderVerificationActionHolderKind | Unset = UNSET
    message: str | Unset = UNSET
    outcome: HolderVerificationActionOutcome | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        deadline_at: str | Unset = UNSET
        if not isinstance(self.deadline_at, Unset):
            deadline_at = self.deadline_at.isoformat()

        holder_kind: str | Unset = UNSET
        if not isinstance(self.holder_kind, Unset):
            holder_kind = self.holder_kind.value

        message = self.message

        outcome: str | Unset = UNSET
        if not isinstance(self.outcome, Unset):
            outcome = self.outcome.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if deadline_at is not UNSET:
            field_dict["deadline_at"] = deadline_at
        if holder_kind is not UNSET:
            field_dict["holder_kind"] = holder_kind
        if message is not UNSET:
            field_dict["message"] = message
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _deadline_at = d.pop("deadline_at", UNSET)
        deadline_at: datetime.datetime | Unset
        if isinstance(_deadline_at, Unset):
            deadline_at = UNSET
        else:
            deadline_at = datetime.datetime.fromisoformat(_deadline_at)

        _holder_kind = d.pop("holder_kind", UNSET)
        holder_kind: HolderVerificationActionHolderKind | Unset
        if isinstance(_holder_kind, Unset):
            holder_kind = UNSET
        else:
            holder_kind = HolderVerificationActionHolderKind(_holder_kind)

        message = d.pop("message", UNSET)

        _outcome = d.pop("outcome", UNSET)
        outcome: HolderVerificationActionOutcome | Unset
        if isinstance(_outcome, Unset):
            outcome = UNSET
        else:
            outcome = HolderVerificationActionOutcome(_outcome)

        note = d.pop("note", UNSET)

        holder_verification_action = cls(
            deadline_at=deadline_at,
            holder_kind=holder_kind,
            message=message,
            outcome=outcome,
            note=note,
        )

        holder_verification_action.additional_properties = d
        return holder_verification_action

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
