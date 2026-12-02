from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_review_kyc_state import AffiliateReviewKycState
from ..models.affiliate_review_state import AffiliateReviewState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliateReview")


@_attrs_define
class AffiliateReview:
    """
    Attributes:
        state (AffiliateReviewState):
        note (str | Unset):
        kyc_state (AffiliateReviewKycState | Unset):
    """

    state: AffiliateReviewState
    note: str | Unset = UNSET
    kyc_state: AffiliateReviewKycState | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        note = self.note

        kyc_state: str | Unset = UNSET
        if not isinstance(self.kyc_state, Unset):
            kyc_state = self.kyc_state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if kyc_state is not UNSET:
            field_dict["kyc_state"] = kyc_state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = AffiliateReviewState(d.pop("state"))

        note = d.pop("note", UNSET)

        _kyc_state = d.pop("kyc_state", UNSET)
        kyc_state: AffiliateReviewKycState | Unset
        if isinstance(_kyc_state, Unset):
            kyc_state = UNSET
        else:
            kyc_state = AffiliateReviewKycState(_kyc_state)

        affiliate_review = cls(
            state=state,
            note=note,
            kyc_state=kyc_state,
        )

        affiliate_review.additional_properties = d
        return affiliate_review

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
