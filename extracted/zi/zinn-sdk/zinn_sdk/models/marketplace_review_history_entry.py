from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_review_history_entry_decision import MarketplaceReviewHistoryEntryDecision
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_policy_match import MarketplacePolicyMatch
    from ..models.marketplace_review_history_entry_field_notes import MarketplaceReviewHistoryEntryFieldNotes


T = TypeVar("T", bound="MarketplaceReviewHistoryEntry")


@_attrs_define
class MarketplaceReviewHistoryEntry:
    """
    Attributes:
        id (UUID):
        submitted_at (datetime.datetime):
        decision (MarketplaceReviewHistoryEntryDecision | Unset): Empty while the submission is still waiting.
        reviewer (str | Unset):
        reason (str | Unset):
        field_notes (MarketplaceReviewHistoryEntryFieldNotes | Unset): Per-field notes, so "the price is wrong" lands on
            the price rather than in a paragraph the Zinner® has to map back onto a form.
        policy_matches (list[MarketplacePolicyMatch] | Unset):
        first_submission (bool | Unset):
        decided_at (datetime.datetime | None | Unset):
    """

    id: UUID
    submitted_at: datetime.datetime
    decision: MarketplaceReviewHistoryEntryDecision | Unset = UNSET
    reviewer: str | Unset = UNSET
    reason: str | Unset = UNSET
    field_notes: MarketplaceReviewHistoryEntryFieldNotes | Unset = UNSET
    policy_matches: list[MarketplacePolicyMatch] | Unset = UNSET
    first_submission: bool | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        submitted_at = self.submitted_at.isoformat()

        decision: str | Unset = UNSET
        if not isinstance(self.decision, Unset):
            decision = self.decision.value

        reviewer = self.reviewer

        reason = self.reason

        field_notes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_notes, Unset):
            field_notes = self.field_notes.to_dict()

        policy_matches: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.policy_matches, Unset):
            policy_matches = []
            for policy_matches_item_data in self.policy_matches:
                policy_matches_item = policy_matches_item_data.to_dict()
                policy_matches.append(policy_matches_item)

        first_submission = self.first_submission

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "submitted_at": submitted_at,
            }
        )
        if decision is not UNSET:
            field_dict["decision"] = decision
        if reviewer is not UNSET:
            field_dict["reviewer"] = reviewer
        if reason is not UNSET:
            field_dict["reason"] = reason
        if field_notes is not UNSET:
            field_dict["field_notes"] = field_notes
        if policy_matches is not UNSET:
            field_dict["policy_matches"] = policy_matches
        if first_submission is not UNSET:
            field_dict["first_submission"] = first_submission
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_policy_match import MarketplacePolicyMatch  # noqa: PLC0415
        from ..models.marketplace_review_history_entry_field_notes import MarketplaceReviewHistoryEntryFieldNotes  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        submitted_at = datetime.datetime.fromisoformat(d.pop("submitted_at"))

        _decision = d.pop("decision", UNSET)
        decision: MarketplaceReviewHistoryEntryDecision | Unset
        if isinstance(_decision, Unset):
            decision = UNSET
        else:
            decision = MarketplaceReviewHistoryEntryDecision(_decision)

        reviewer = d.pop("reviewer", UNSET)

        reason = d.pop("reason", UNSET)

        _field_notes = d.pop("field_notes", UNSET)
        field_notes: MarketplaceReviewHistoryEntryFieldNotes | Unset
        if isinstance(_field_notes, Unset):
            field_notes = UNSET
        else:
            field_notes = MarketplaceReviewHistoryEntryFieldNotes.from_dict(_field_notes)

        _policy_matches = d.pop("policy_matches", UNSET)
        policy_matches: list[MarketplacePolicyMatch] | Unset = UNSET
        if _policy_matches is not UNSET:
            policy_matches = []
            for policy_matches_item_data in _policy_matches:
                policy_matches_item = MarketplacePolicyMatch.from_dict(policy_matches_item_data)

                policy_matches.append(policy_matches_item)

        first_submission = d.pop("first_submission", UNSET)

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        marketplace_review_history_entry = cls(
            id=id,
            submitted_at=submitted_at,
            decision=decision,
            reviewer=reviewer,
            reason=reason,
            field_notes=field_notes,
            policy_matches=policy_matches,
            first_submission=first_submission,
            decided_at=decided_at,
        )

        marketplace_review_history_entry.additional_properties = d
        return marketplace_review_history_entry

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
