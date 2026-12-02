from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_rule_write_status import BoardAutomationRuleWriteStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_automation_action import BoardAutomationAction
    from ..models.board_automation_condition import BoardAutomationCondition
    from ..models.board_automation_rule_write_trigger_config import BoardAutomationRuleWriteTriggerConfig


T = TypeVar("T", bound="BoardAutomationRuleWrite")


@_attrs_define
class BoardAutomationRuleWrite:
    """
    Attributes:
        name (str):
        trigger (str):
        description (str | Unset):
        trigger_config (BoardAutomationRuleWriteTriggerConfig | Unset): Per-trigger settings, e.g. `hours_before` for
            "due date approaching".
        conditions (list[BoardAutomationCondition] | Unset): ANDed. An empty list means the rule always matches its
            trigger.
        actions (list[BoardAutomationAction] | Unset):
        status (BoardAutomationRuleWriteStatus | Unset):
        position (int | Unset):
    """

    name: str
    trigger: str
    description: str | Unset = UNSET
    trigger_config: BoardAutomationRuleWriteTriggerConfig | Unset = UNSET
    conditions: list[BoardAutomationCondition] | Unset = UNSET
    actions: list[BoardAutomationAction] | Unset = UNSET
    status: BoardAutomationRuleWriteStatus | Unset = UNSET
    position: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        trigger = self.trigger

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

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        position = self.position

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "trigger": trigger,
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
        if status is not UNSET:
            field_dict["status"] = status
        if position is not UNSET:
            field_dict["position"] = position

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_action import BoardAutomationAction  # noqa: PLC0415
        from ..models.board_automation_condition import BoardAutomationCondition  # noqa: PLC0415
        from ..models.board_automation_rule_write_trigger_config import BoardAutomationRuleWriteTriggerConfig  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        trigger = d.pop("trigger")

        description = d.pop("description", UNSET)

        _trigger_config = d.pop("trigger_config", UNSET)
        trigger_config: BoardAutomationRuleWriteTriggerConfig | Unset
        if isinstance(_trigger_config, Unset):
            trigger_config = UNSET
        else:
            trigger_config = BoardAutomationRuleWriteTriggerConfig.from_dict(_trigger_config)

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

        _status = d.pop("status", UNSET)
        status: BoardAutomationRuleWriteStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = BoardAutomationRuleWriteStatus(_status)

        position = d.pop("position", UNSET)

        board_automation_rule_write = cls(
            name=name,
            trigger=trigger,
            description=description,
            trigger_config=trigger_config,
            conditions=conditions,
            actions=actions,
            status=status,
            position=position,
        )

        board_automation_rule_write.additional_properties = d
        return board_automation_rule_write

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
