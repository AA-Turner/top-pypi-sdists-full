from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_payout_method_review_action import AdminPayoutMethodReviewAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPayoutMethodReview")


@_attrs_define
class AdminPayoutMethodReview:
    """
    Attributes:
        action (AdminPayoutMethodReviewAction): `verify` makes the destination payable and starts the 48-hour cooling-
            off; `reject` refuses it with a reason the seller sees; `notified` records that the change notice went to the
            seller's old contact details.
        reason (str | Unset): Required for `reject`. Shown to the seller verbatim.
    """

    action: AdminPayoutMethodReviewAction
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = AdminPayoutMethodReviewAction(d.pop("action"))

        reason = d.pop("reason", UNSET)

        admin_payout_method_review = cls(
            action=action,
            reason=reason,
        )

        admin_payout_method_review.additional_properties = d
        return admin_payout_method_review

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
