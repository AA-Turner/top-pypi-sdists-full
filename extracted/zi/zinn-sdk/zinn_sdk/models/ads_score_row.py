from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_score_row_basis import AdsScoreRowBasis
from ..models.ads_score_row_source import AdsScoreRowSource
from ..models.ads_score_row_undo_state import AdsScoreRowUndoState
from ..models.ads_score_row_verdict import AdsScoreRowVerdict

if TYPE_CHECKING:
    from ..models.ads_score_row_expected import AdsScoreRowExpected


T = TypeVar("T", bound="AdsScoreRow")


@_attrs_define
class AdsScoreRow:
    """za-214 — one automatic change's stated expected effect and its measured 14-day verdict. Money in micros of
    `currency`; outcomes in thousandths.

        Attributes:
            id (UUID):
            source (AdsScoreRowSource):
            change_id (None | UUID):
            action (str): The action class (negatives, keywords, pauses, budgets, bids, …).
            campaign_id (str): Blank: the change names no campaign (the whole account is measured).
            campaign (str):
            applied_at (datetime.datetime):
            due_at (datetime.datetime):
            expected (AdsScoreRowExpected):
            basis (AdsScoreRowBasis):
            outcomes_before_milli (int):
            outcomes_after_milli (int):
            cost_before_micros (int):
            cost_after_micros (int):
            currency (str):
            change_bp (int | None):
            verdict (AdsScoreRowVerdict):
            scored_at (datetime.datetime | None):
            undo_state (AdsScoreRowUndoState):
            undo_at (datetime.datetime | None):
            suggestion_id (None | UUID):
    """

    id: UUID
    source: AdsScoreRowSource
    change_id: None | UUID
    action: str
    campaign_id: str
    campaign: str
    applied_at: datetime.datetime
    due_at: datetime.datetime
    expected: AdsScoreRowExpected
    basis: AdsScoreRowBasis
    outcomes_before_milli: int
    outcomes_after_milli: int
    cost_before_micros: int
    cost_after_micros: int
    currency: str
    change_bp: int | None
    verdict: AdsScoreRowVerdict
    scored_at: datetime.datetime | None
    undo_state: AdsScoreRowUndoState
    undo_at: datetime.datetime | None
    suggestion_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        source = self.source.value

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        action = self.action

        campaign_id = self.campaign_id

        campaign = self.campaign

        applied_at = self.applied_at.isoformat()

        due_at = self.due_at.isoformat()

        expected = self.expected.to_dict()

        basis = self.basis.value

        outcomes_before_milli = self.outcomes_before_milli

        outcomes_after_milli = self.outcomes_after_milli

        cost_before_micros = self.cost_before_micros

        cost_after_micros = self.cost_after_micros

        currency = self.currency

        change_bp: int | None
        change_bp = self.change_bp

        verdict = self.verdict.value

        scored_at: None | str
        if isinstance(self.scored_at, datetime.datetime):
            scored_at = self.scored_at.isoformat()
        else:
            scored_at = self.scored_at

        undo_state = self.undo_state.value

        undo_at: None | str
        if isinstance(self.undo_at, datetime.datetime):
            undo_at = self.undo_at.isoformat()
        else:
            undo_at = self.undo_at

        suggestion_id: None | str
        if isinstance(self.suggestion_id, UUID):
            suggestion_id = str(self.suggestion_id)
        else:
            suggestion_id = self.suggestion_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source": source,
                "change_id": change_id,
                "action": action,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "applied_at": applied_at,
                "due_at": due_at,
                "expected": expected,
                "basis": basis,
                "outcomes_before_milli": outcomes_before_milli,
                "outcomes_after_milli": outcomes_after_milli,
                "cost_before_micros": cost_before_micros,
                "cost_after_micros": cost_after_micros,
                "currency": currency,
                "change_bp": change_bp,
                "verdict": verdict,
                "scored_at": scored_at,
                "undo_state": undo_state,
                "undo_at": undo_at,
                "suggestion_id": suggestion_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_score_row_expected import AdsScoreRowExpected  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source = AdsScoreRowSource(d.pop("source"))

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        action = d.pop("action")

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        applied_at = datetime.datetime.fromisoformat(d.pop("applied_at"))

        due_at = datetime.datetime.fromisoformat(d.pop("due_at"))

        expected = AdsScoreRowExpected.from_dict(d.pop("expected"))

        basis = AdsScoreRowBasis(d.pop("basis"))

        outcomes_before_milli = d.pop("outcomes_before_milli")

        outcomes_after_milli = d.pop("outcomes_after_milli")

        cost_before_micros = d.pop("cost_before_micros")

        cost_after_micros = d.pop("cost_after_micros")

        currency = d.pop("currency")

        def _parse_change_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        change_bp = _parse_change_bp(d.pop("change_bp"))

        verdict = AdsScoreRowVerdict(d.pop("verdict"))

        def _parse_scored_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scored_at_type_0 = datetime.datetime.fromisoformat(data)

                return scored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        scored_at = _parse_scored_at(d.pop("scored_at"))

        undo_state = AdsScoreRowUndoState(d.pop("undo_state"))

        def _parse_undo_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_at_type_0 = datetime.datetime.fromisoformat(data)

                return undo_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undo_at = _parse_undo_at(d.pop("undo_at"))

        def _parse_suggestion_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suggestion_id_type_0 = UUID(data)

                return suggestion_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        suggestion_id = _parse_suggestion_id(d.pop("suggestion_id"))

        ads_score_row = cls(
            id=id,
            source=source,
            change_id=change_id,
            action=action,
            campaign_id=campaign_id,
            campaign=campaign,
            applied_at=applied_at,
            due_at=due_at,
            expected=expected,
            basis=basis,
            outcomes_before_milli=outcomes_before_milli,
            outcomes_after_milli=outcomes_after_milli,
            cost_before_micros=cost_before_micros,
            cost_after_micros=cost_after_micros,
            currency=currency,
            change_bp=change_bp,
            verdict=verdict,
            scored_at=scored_at,
            undo_state=undo_state,
            undo_at=undo_at,
            suggestion_id=suggestion_id,
        )

        ads_score_row.additional_properties = d
        return ads_score_row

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
