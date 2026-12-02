from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_verification_document_review_action import AdminVerificationDocumentReviewAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationDocumentReview")


@_attrs_define
class AdminVerificationDocumentReview:
    """
    Attributes:
        action (AdminVerificationDocumentReviewAction):
        expires_on (datetime.date | Unset): Required when accepting a `photo_id` — the date printed on the document.
            Refused for a `proof_of_address`, whose window is always 12 months from acceptance.
        reason (str | Unset): Required for `reject`. Shown to the seller verbatim.
    """

    action: AdminVerificationDocumentReviewAction
    expires_on: datetime.date | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        expires_on: str | Unset = UNSET
        if not isinstance(self.expires_on, Unset):
            expires_on = self.expires_on.isoformat()

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if expires_on is not UNSET:
            field_dict["expires_on"] = expires_on
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = AdminVerificationDocumentReviewAction(d.pop("action"))

        _expires_on = d.pop("expires_on", UNSET)
        expires_on: datetime.date | Unset
        if isinstance(_expires_on, Unset):
            expires_on = UNSET
        else:
            expires_on = datetime.date.fromisoformat(_expires_on)

        reason = d.pop("reason", UNSET)

        admin_verification_document_review = cls(
            action=action,
            expires_on=expires_on,
            reason=reason,
        )

        admin_verification_document_review.additional_properties = d
        return admin_verification_document_review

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
