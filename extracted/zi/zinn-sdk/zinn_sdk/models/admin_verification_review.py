from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_verification_review_action import AdminVerificationReviewAction
from ..models.admin_verification_review_result import AdminVerificationReviewResult
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationReview")


@_attrs_define
class AdminVerificationReview:
    """
    Attributes:
        action (AdminVerificationReviewAction): `begin` takes the file off the queue so two reviewers do not decide it
            twice; `screen` records the sanctions/PEP result; `approve` and `reject` decide it.
        reason (str | Unset): Required for `reject`. Shown to the seller verbatim.
        result (AdminVerificationReviewResult | Unset): Required for `screen`. `not_screened` is refused — recording
            "not screened" is not a screen.
        note (str | Unset): For `screen` — which lists were checked and what was seen.
    """

    action: AdminVerificationReviewAction
    reason: str | Unset = UNSET
    result: AdminVerificationReviewResult | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        reason = self.reason

        result: str | Unset = UNSET
        if not isinstance(self.result, Unset):
            result = self.result.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if result is not UNSET:
            field_dict["result"] = result
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = AdminVerificationReviewAction(d.pop("action"))

        reason = d.pop("reason", UNSET)

        _result = d.pop("result", UNSET)
        result: AdminVerificationReviewResult | Unset
        if isinstance(_result, Unset):
            result = UNSET
        else:
            result = AdminVerificationReviewResult(_result)

        note = d.pop("note", UNSET)

        admin_verification_review = cls(
            action=action,
            reason=reason,
            result=result,
            note=note,
        )

        admin_verification_review.additional_properties = d
        return admin_verification_review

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
