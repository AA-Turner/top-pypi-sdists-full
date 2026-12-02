from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_outcome import BoardAutomationOutcome
from ..models.board_automation_trigger_source import BoardAutomationTriggerSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_automation_action_result import BoardAutomationActionResult
    from ..models.board_automation_condition_result import BoardAutomationConditionResult


T = TypeVar("T", bound="BoardAutomationRun")


@_attrs_define
class BoardAutomationRun:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        trigger (str):
        outcome (BoardAutomationOutcome):
        created_at (datetime.datetime):
        rule_name (str | Unset): The rule's name as it was when the run happened, copied onto the run for the same
            reason `card_title` below is: deleting a rule must not erase the account of what it did while it existed. Empty
            on rows written before the field existed, where a client falls back to `rule_id`.
        card_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_title (str | Unset): Kept as text rather than joined, so the history survives the card being deleted
            instead of reading "(deleted) moved to Done".
        source (BoardAutomationTriggerSource | Unset): Where the act that fired a trigger came from. Every trigger
            publishes this as a condition field, so *"when a card moves, except when GitHub moved it"* is a rule rather than
            code on either side.
        reason (str | Unset):
        condition_results (list[BoardAutomationConditionResult] | Unset):
        action_results (list[BoardAutomationActionResult] | Unset):
        duration_ms (int | Unset):
        chain_depth (int | Unset): How deep in a rule-triggering-rule chain this run sat. 0 = a person or an outside
            system started it.
    """

    id: UUID
    rule_id: UUID
    board_id: UUID
    trigger: str
    outcome: BoardAutomationOutcome
    created_at: datetime.datetime
    rule_name: str | Unset = UNSET
    card_id: UUID | Unset = UNSET
    card_title: str | Unset = UNSET
    source: BoardAutomationTriggerSource | Unset = UNSET
    reason: str | Unset = UNSET
    condition_results: list[BoardAutomationConditionResult] | Unset = UNSET
    action_results: list[BoardAutomationActionResult] | Unset = UNSET
    duration_ms: int | Unset = UNSET
    chain_depth: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        rule_id = str(self.rule_id)

        board_id = str(self.board_id)

        trigger = self.trigger

        outcome = self.outcome.value

        created_at = self.created_at.isoformat()

        rule_name = self.rule_name

        card_id: str | Unset = UNSET
        if not isinstance(self.card_id, Unset):
            card_id = str(self.card_id)

        card_title = self.card_title

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        reason = self.reason

        condition_results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.condition_results, Unset):
            condition_results = []
            for condition_results_item_data in self.condition_results:
                condition_results_item = condition_results_item_data.to_dict()
                condition_results.append(condition_results_item)

        action_results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.action_results, Unset):
            action_results = []
            for action_results_item_data in self.action_results:
                action_results_item = action_results_item_data.to_dict()
                action_results.append(action_results_item)

        duration_ms = self.duration_ms

        chain_depth = self.chain_depth

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "rule_id": rule_id,
                "board_id": board_id,
                "trigger": trigger,
                "outcome": outcome,
                "created_at": created_at,
            }
        )
        if rule_name is not UNSET:
            field_dict["rule_name"] = rule_name
        if card_id is not UNSET:
            field_dict["card_id"] = card_id
        if card_title is not UNSET:
            field_dict["card_title"] = card_title
        if source is not UNSET:
            field_dict["source"] = source
        if reason is not UNSET:
            field_dict["reason"] = reason
        if condition_results is not UNSET:
            field_dict["condition_results"] = condition_results
        if action_results is not UNSET:
            field_dict["action_results"] = action_results
        if duration_ms is not UNSET:
            field_dict["duration_ms"] = duration_ms
        if chain_depth is not UNSET:
            field_dict["chain_depth"] = chain_depth

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_action_result import BoardAutomationActionResult  # noqa: PLC0415
        from ..models.board_automation_condition_result import BoardAutomationConditionResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        rule_id = UUID(d.pop("rule_id"))

        board_id = UUID(d.pop("board_id"))

        trigger = d.pop("trigger")

        outcome = BoardAutomationOutcome(d.pop("outcome"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        rule_name = d.pop("rule_name", UNSET)

        _card_id = d.pop("card_id", UNSET)
        card_id: UUID | Unset
        if isinstance(_card_id, Unset):
            card_id = UNSET
        else:
            card_id = UUID(_card_id)

        card_title = d.pop("card_title", UNSET)

        _source = d.pop("source", UNSET)
        source: BoardAutomationTriggerSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = BoardAutomationTriggerSource(_source)

        reason = d.pop("reason", UNSET)

        _condition_results = d.pop("condition_results", UNSET)
        condition_results: list[BoardAutomationConditionResult] | Unset = UNSET
        if _condition_results is not UNSET:
            condition_results = []
            for condition_results_item_data in _condition_results:
                condition_results_item = BoardAutomationConditionResult.from_dict(condition_results_item_data)

                condition_results.append(condition_results_item)

        _action_results = d.pop("action_results", UNSET)
        action_results: list[BoardAutomationActionResult] | Unset = UNSET
        if _action_results is not UNSET:
            action_results = []
            for action_results_item_data in _action_results:
                action_results_item = BoardAutomationActionResult.from_dict(action_results_item_data)

                action_results.append(action_results_item)

        duration_ms = d.pop("duration_ms", UNSET)

        chain_depth = d.pop("chain_depth", UNSET)

        board_automation_run = cls(
            id=id,
            rule_id=rule_id,
            board_id=board_id,
            trigger=trigger,
            outcome=outcome,
            created_at=created_at,
            rule_name=rule_name,
            card_id=card_id,
            card_title=card_title,
            source=source,
            reason=reason,
            condition_results=condition_results,
            action_results=action_results,
            duration_ms=duration_ms,
            chain_depth=chain_depth,
        )

        board_automation_run.additional_properties = d
        return board_automation_run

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
