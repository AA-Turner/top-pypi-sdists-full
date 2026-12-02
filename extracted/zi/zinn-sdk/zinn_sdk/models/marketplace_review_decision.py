from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_review_decision_action import MarketplaceReviewDecisionAction
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_review_decision_field_notes import MarketplaceReviewDecisionFieldNotes


T = TypeVar("T", bound="MarketplaceReviewDecision")


@_attrs_define
class MarketplaceReviewDecision:
    """
    Attributes:
        action (MarketplaceReviewDecisionAction): `take_down` (s1006, owner D56) applies to a LIVE or paused listing —
            typically one that published itself: it goes back to draft, the seller receives the reason as "changes
            requested", and a resubmission runs the same automatic check again.
        reason (str | Unset): Required for everything except `approve`, and shown to the Zinner® verbatim. A refusal
            with no instruction produces the same submission again.
        field_notes (MarketplaceReviewDecisionFieldNotes | Unset):
    """

    action: MarketplaceReviewDecisionAction
    reason: str | Unset = UNSET
    field_notes: MarketplaceReviewDecisionFieldNotes | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        reason = self.reason

        field_notes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_notes, Unset):
            field_notes = self.field_notes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if field_notes is not UNSET:
            field_dict["field_notes"] = field_notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_review_decision_field_notes import MarketplaceReviewDecisionFieldNotes  # noqa: PLC0415

        d = dict(src_dict)
        action = MarketplaceReviewDecisionAction(d.pop("action"))

        reason = d.pop("reason", UNSET)

        _field_notes = d.pop("field_notes", UNSET)
        field_notes: MarketplaceReviewDecisionFieldNotes | Unset
        if isinstance(_field_notes, Unset):
            field_notes = UNSET
        else:
            field_notes = MarketplaceReviewDecisionFieldNotes.from_dict(_field_notes)

        marketplace_review_decision = cls(
            action=action,
            reason=reason,
            field_notes=field_notes,
        )

        marketplace_review_decision.additional_properties = d
        return marketplace_review_decision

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
