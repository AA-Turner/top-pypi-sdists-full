from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_triage_autosend_blocked_reason import TicketTriageAutosendBlockedReason
from ..models.ticket_triage_confidence import TicketTriageConfidence
from ..models.ticket_triage_status import TicketTriageStatus
from ..models.ticket_triage_suggested_category import TicketTriageSuggestedCategory

T = TypeVar("T", bound="TicketTriage")


@_attrs_define
class TicketTriage:
    """The AI's read on one ticket (docs/41 §6): a suggested priority and category, a draft reply grounded in a snapshot of
    the customer's site, and what it cost.
    Nothing here is applied to the ticket — `suggested_priority` sits beside `priority` and never overwrites it. The one
    field that records something the customer actually received is `auto_sent_at`.

        Attributes:
            status (TicketTriageStatus): `pending` — claimed, model call in flight. `ready` — a draft exists. `skipped` —
                triage is switched off, or the ticket vanished. `failed` — the call or its answer was unusable; see `error`.
                `skipped` and `failed` are deliberately distinct: "we chose not to" and "we tried and it broke" are different
                operational facts.
            suggested_priority (str): Suggested, never applied. Empty until the triage is `ready`.
            suggested_category (TicketTriageSuggestedCategory): Which staff queue this belongs to. Empty until the triage is
                `ready`.
            confidence (TicketTriageConfidence): The model's own view of whether the draft is sendable as-is. A **self-
                assessment**: it is a necessary condition for auto-send and never a sufficient one — see
                `autosend_blocked_reason`.
            summary (str): One line for the staff queue.
            draft_reply (str): The proposed reply. Also rendered into a staff-internal note on the thread; this field is
                what the console's "Insert into reply" pastes, so the two surfaces have one source.
            model (str): The model id **as the provider reported it**, which is not always the id we requested — several
                Anthropic ids are aliases that resolve to a dated snapshot, and only the reported one prices correctly.
            prompt_tokens (int):
            completion_tokens (int):
            estimated_cost_micros (int | None): Estimated spend in micro-USD (integer minor-of-minor units, never a float).
                `null` when the model has no published price — preserved rather than coerced to 0, because an unpriced call
                reporting zero cost is indistinguishable from a free one.
            auto_sent_at (datetime.datetime | None): Non-null **iff** this draft was sent to the customer with no human in
                the loop (owner ruling 2026-08-14: permitted for high-confidence, non-money tickets). Null is the overwhelmingly
                common case. Every non-null row also has an `agent:ticket-triage` audit entry visible on admin → Agent Activity.
            autosend_blocked_reason (TicketTriageAutosendBlockedReason): Empty when the draft was auto-sent; otherwise the
                gate that stopped it. Recorded on every triage, including ones that were never close to eligible, so "why did
                this not auto-send?" has an answer that is not a re-reading of the policy.
            error (str): Why the triage failed, when `status` is `failed`. Never a traceback.
            created_at (datetime.datetime):
            completed_at (datetime.datetime | None):
    """

    status: TicketTriageStatus
    suggested_priority: str
    suggested_category: TicketTriageSuggestedCategory
    confidence: TicketTriageConfidence
    summary: str
    draft_reply: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_micros: int | None
    auto_sent_at: datetime.datetime | None
    autosend_blocked_reason: TicketTriageAutosendBlockedReason
    error: str
    created_at: datetime.datetime
    completed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        suggested_priority = self.suggested_priority

        suggested_category = self.suggested_category.value

        confidence = self.confidence.value

        summary = self.summary

        draft_reply = self.draft_reply

        model = self.model

        prompt_tokens = self.prompt_tokens

        completion_tokens = self.completion_tokens

        estimated_cost_micros: int | None
        estimated_cost_micros = self.estimated_cost_micros

        auto_sent_at: None | str
        if isinstance(self.auto_sent_at, datetime.datetime):
            auto_sent_at = self.auto_sent_at.isoformat()
        else:
            auto_sent_at = self.auto_sent_at

        autosend_blocked_reason = self.autosend_blocked_reason.value

        error = self.error

        created_at = self.created_at.isoformat()

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "suggested_priority": suggested_priority,
                "suggested_category": suggested_category,
                "confidence": confidence,
                "summary": summary,
                "draft_reply": draft_reply,
                "model": model,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "estimated_cost_micros": estimated_cost_micros,
                "auto_sent_at": auto_sent_at,
                "autosend_blocked_reason": autosend_blocked_reason,
                "error": error,
                "created_at": created_at,
                "completed_at": completed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = TicketTriageStatus(d.pop("status"))

        suggested_priority = d.pop("suggested_priority")

        suggested_category = TicketTriageSuggestedCategory(d.pop("suggested_category"))

        confidence = TicketTriageConfidence(d.pop("confidence"))

        summary = d.pop("summary")

        draft_reply = d.pop("draft_reply")

        model = d.pop("model")

        prompt_tokens = d.pop("prompt_tokens")

        completion_tokens = d.pop("completion_tokens")

        def _parse_estimated_cost_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        estimated_cost_micros = _parse_estimated_cost_micros(d.pop("estimated_cost_micros"))

        def _parse_auto_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return auto_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        auto_sent_at = _parse_auto_sent_at(d.pop("auto_sent_at"))

        autosend_blocked_reason = TicketTriageAutosendBlockedReason(d.pop("autosend_blocked_reason"))

        error = d.pop("error")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_completed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        completed_at = _parse_completed_at(d.pop("completed_at"))

        ticket_triage = cls(
            status=status,
            suggested_priority=suggested_priority,
            suggested_category=suggested_category,
            confidence=confidence,
            summary=summary,
            draft_reply=draft_reply,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_micros=estimated_cost_micros,
            auto_sent_at=auto_sent_at,
            autosend_blocked_reason=autosend_blocked_reason,
            error=error,
            created_at=created_at,
            completed_at=completed_at,
        )

        ticket_triage.additional_properties = d
        return ticket_triage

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
