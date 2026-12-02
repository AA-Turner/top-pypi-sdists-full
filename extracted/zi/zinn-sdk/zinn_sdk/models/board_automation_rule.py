from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_status import BoardAutomationStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_automation_action import BoardAutomationAction
    from ..models.board_automation_condition import BoardAutomationCondition
    from ..models.board_automation_rule_trigger_config import BoardAutomationRuleTriggerConfig


T = TypeVar("T", bound="BoardAutomationRule")


@_attrs_define
class BoardAutomationRule:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        trigger (str):
        status (BoardAutomationStatus): `suspended` means WE paused it after repeated failure and it carries a reason
            the customer has not read. It is a third state rather than a reuse of `disabled`, because collapsing them makes
            our decision look like theirs.
        description (str | Unset):
        trigger_config (BoardAutomationRuleTriggerConfig | Unset):
        conditions (list[BoardAutomationCondition] | Unset):
        actions (list[BoardAutomationAction] | Unset):
        position (int | Unset):
        run_count (int | Unset):
        fired_count (int | Unset):
        consecutive_failures (int | Unset):
        suspended_reason (str | Unset): Why we paused this rule, in authored copy from a closed table — never an
            exception, a status or a message from our own code. The per-failure detail lives on each run (`action_results`),
            which is the surface built to answer "what did action three do"; this field answers "why is it off". Example: We
            paused this rule after it failed several times in a row. Open its history to see what each action did, fix the
            cause, then switch the rule back on..
        suspended_at (datetime.datetime | None | Unset):
        last_fired_at (datetime.datetime | None | Unset):
        last_run_at (datetime.datetime | None | Unset):
        next_due_at (datetime.datetime | None | Unset): Only set for a wall-clock rule. Null for a rule on a live act.
        created_at (datetime.datetime | Unset):
        updated_at (datetime.datetime | Unset):
    """

    id: UUID
    board_id: UUID
    name: str
    trigger: str
    status: BoardAutomationStatus
    description: str | Unset = UNSET
    trigger_config: BoardAutomationRuleTriggerConfig | Unset = UNSET
    conditions: list[BoardAutomationCondition] | Unset = UNSET
    actions: list[BoardAutomationAction] | Unset = UNSET
    position: int | Unset = UNSET
    run_count: int | Unset = UNSET
    fired_count: int | Unset = UNSET
    consecutive_failures: int | Unset = UNSET
    suspended_reason: str | Unset = UNSET
    suspended_at: datetime.datetime | None | Unset = UNSET
    last_fired_at: datetime.datetime | None | Unset = UNSET
    last_run_at: datetime.datetime | None | Unset = UNSET
    next_due_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        name = self.name

        trigger = self.trigger

        status = self.status.value

        description = self.description

        trigger_config: dict[str, Any] | Unset = UNSET
        if not isinstance(self.trigger_config, Unset):
            trigger_config = self.trigger_config.to_dict()

        conditions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.conditions, Unset):
            conditions = []
            for conditions_item_data in self.conditions:
                conditions_item = conditions_item_data.to_dict()
                conditions.append(conditions_item)

        actions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.actions, Unset):
            actions = []
            for actions_item_data in self.actions:
                actions_item = actions_item_data.to_dict()
                actions.append(actions_item)

        position = self.position

        run_count = self.run_count

        fired_count = self.fired_count

        consecutive_failures = self.consecutive_failures

        suspended_reason = self.suspended_reason

        suspended_at: None | str | Unset
        if isinstance(self.suspended_at, Unset):
            suspended_at = UNSET
        elif isinstance(self.suspended_at, datetime.datetime):
            suspended_at = self.suspended_at.isoformat()
        else:
            suspended_at = self.suspended_at

        last_fired_at: None | str | Unset
        if isinstance(self.last_fired_at, Unset):
            last_fired_at = UNSET
        elif isinstance(self.last_fired_at, datetime.datetime):
            last_fired_at = self.last_fired_at.isoformat()
        else:
            last_fired_at = self.last_fired_at

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        next_due_at: None | str | Unset
        if isinstance(self.next_due_at, Unset):
            next_due_at = UNSET
        elif isinstance(self.next_due_at, datetime.datetime):
            next_due_at = self.next_due_at.isoformat()
        else:
            next_due_at = self.next_due_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "name": name,
                "trigger": trigger,
                "status": status,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if trigger_config is not UNSET:
            field_dict["trigger_config"] = trigger_config
        if conditions is not UNSET:
            field_dict["conditions"] = conditions
        if actions is not UNSET:
            field_dict["actions"] = actions
        if position is not UNSET:
            field_dict["position"] = position
        if run_count is not UNSET:
            field_dict["run_count"] = run_count
        if fired_count is not UNSET:
            field_dict["fired_count"] = fired_count
        if consecutive_failures is not UNSET:
            field_dict["consecutive_failures"] = consecutive_failures
        if suspended_reason is not UNSET:
            field_dict["suspended_reason"] = suspended_reason
        if suspended_at is not UNSET:
            field_dict["suspended_at"] = suspended_at
        if last_fired_at is not UNSET:
            field_dict["last_fired_at"] = last_fired_at
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
        if next_due_at is not UNSET:
            field_dict["next_due_at"] = next_due_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_action import BoardAutomationAction  # noqa: PLC0415
        from ..models.board_automation_condition import BoardAutomationCondition  # noqa: PLC0415
        from ..models.board_automation_rule_trigger_config import BoardAutomationRuleTriggerConfig  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        name = d.pop("name")

        trigger = d.pop("trigger")

        status = BoardAutomationStatus(d.pop("status"))

        description = d.pop("description", UNSET)

        _trigger_config = d.pop("trigger_config", UNSET)
        trigger_config: BoardAutomationRuleTriggerConfig | Unset
        if isinstance(_trigger_config, Unset):
            trigger_config = UNSET
        else:
            trigger_config = BoardAutomationRuleTriggerConfig.from_dict(_trigger_config)

        _conditions = d.pop("conditions", UNSET)
        conditions: list[BoardAutomationCondition] | Unset = UNSET
        if _conditions is not UNSET:
            conditions = []
            for conditions_item_data in _conditions:
                conditions_item = BoardAutomationCondition.from_dict(conditions_item_data)

                conditions.append(conditions_item)

        _actions = d.pop("actions", UNSET)
        actions: list[BoardAutomationAction] | Unset = UNSET
        if _actions is not UNSET:
            actions = []
            for actions_item_data in _actions:
                actions_item = BoardAutomationAction.from_dict(actions_item_data)

                actions.append(actions_item)

        position = d.pop("position", UNSET)

        run_count = d.pop("run_count", UNSET)

        fired_count = d.pop("fired_count", UNSET)

        consecutive_failures = d.pop("consecutive_failures", UNSET)

        suspended_reason = d.pop("suspended_reason", UNSET)

        def _parse_suspended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        suspended_at = _parse_suspended_at(d.pop("suspended_at", UNSET))

        def _parse_last_fired_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_fired_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_fired_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_fired_at = _parse_last_fired_at(d.pop("last_fired_at", UNSET))

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        def _parse_next_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_due_at = _parse_next_due_at(d.pop("next_due_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        board_automation_rule = cls(
            id=id,
            board_id=board_id,
            name=name,
            trigger=trigger,
            status=status,
            description=description,
            trigger_config=trigger_config,
            conditions=conditions,
            actions=actions,
            position=position,
            run_count=run_count,
            fired_count=fired_count,
            consecutive_failures=consecutive_failures,
            suspended_reason=suspended_reason,
            suspended_at=suspended_at,
            last_fired_at=last_fired_at,
            last_run_at=last_run_at,
            next_due_at=next_due_at,
            created_at=created_at,
            updated_at=updated_at,
        )

        board_automation_rule.additional_properties = d
        return board_automation_rule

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
