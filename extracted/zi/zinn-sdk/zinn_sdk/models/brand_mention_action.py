from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_mention_action_kind import BrandMentionActionKind
from ..models.brand_mention_action_reason import BrandMentionActionReason

T = TypeVar("T", bound="BrandMentionAction")


@_attrs_define
class BrandMentionAction:
    """One suggested action for a negative mention, read from the stored page with fixed rules (no model call).
    `claim_listing`: a directory or review listing the business can claim and correct. `update_request`: an out-of-date
    copy (a plugin mirror, a stale profile); the draft asks the site to update it. `correction_request`: a page saying
    something negative; the draft asks the author to review and correct it. `no_action`: the negative reading is a
    misread (a press release, a listing with no reviews yet).

        Attributes:
            kind (BrandMentionActionKind):
            reason (BrandMentionActionReason):
    """

    kind: BrandMentionActionKind
    reason: BrandMentionActionReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = BrandMentionActionKind(d.pop("kind"))

        reason = BrandMentionActionReason(d.pop("reason"))

        brand_mention_action = cls(
            kind=kind,
            reason=reason,
        )

        brand_mention_action.additional_properties = d
        return brand_mention_action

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
