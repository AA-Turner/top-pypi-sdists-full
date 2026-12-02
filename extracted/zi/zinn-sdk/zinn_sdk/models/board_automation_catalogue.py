from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.board_automation_action_spec import BoardAutomationActionSpec
    from ..models.board_automation_operator_spec import BoardAutomationOperatorSpec
    from ..models.board_automation_trigger_spec import BoardAutomationTriggerSpec
    from ..models.board_platform_event_spec import BoardPlatformEventSpec


T = TypeVar("T", bound="BoardAutomationCatalogue")


@_attrs_define
class BoardAutomationCatalogue:
    """
    Attributes:
        triggers (list[BoardAutomationTriggerSpec]):
        actions (list[BoardAutomationActionSpec]):
        operators (list[BoardAutomationOperatorSpec]):
        platform_events (list[BoardPlatformEventSpec]):
    """

    triggers: list[BoardAutomationTriggerSpec]
    actions: list[BoardAutomationActionSpec]
    operators: list[BoardAutomationOperatorSpec]
    platform_events: list[BoardPlatformEventSpec]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        triggers = []
        for triggers_item_data in self.triggers:
            triggers_item = triggers_item_data.to_dict()
            triggers.append(triggers_item)

        actions = []
        for actions_item_data in self.actions:
            actions_item = actions_item_data.to_dict()
            actions.append(actions_item)

        operators = []
        for operators_item_data in self.operators:
            operators_item = operators_item_data.to_dict()
            operators.append(operators_item)

        platform_events = []
        for platform_events_item_data in self.platform_events:
            platform_events_item = platform_events_item_data.to_dict()
            platform_events.append(platform_events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "triggers": triggers,
                "actions": actions,
                "operators": operators,
                "platform_events": platform_events,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_action_spec import BoardAutomationActionSpec  # noqa: PLC0415
        from ..models.board_automation_operator_spec import BoardAutomationOperatorSpec  # noqa: PLC0415
        from ..models.board_automation_trigger_spec import BoardAutomationTriggerSpec  # noqa: PLC0415
        from ..models.board_platform_event_spec import BoardPlatformEventSpec  # noqa: PLC0415

        d = dict(src_dict)
        triggers = []
        _triggers = d.pop("triggers")
        for triggers_item_data in _triggers:
            triggers_item = BoardAutomationTriggerSpec.from_dict(triggers_item_data)

            triggers.append(triggers_item)

        actions = []
        _actions = d.pop("actions")
        for actions_item_data in _actions:
            actions_item = BoardAutomationActionSpec.from_dict(actions_item_data)

            actions.append(actions_item)

        operators = []
        _operators = d.pop("operators")
        for operators_item_data in _operators:
            operators_item = BoardAutomationOperatorSpec.from_dict(operators_item_data)

            operators.append(operators_item)

        platform_events = []
        _platform_events = d.pop("platform_events")
        for platform_events_item_data in _platform_events:
            platform_events_item = BoardPlatformEventSpec.from_dict(platform_events_item_data)

            platform_events.append(platform_events_item)

        board_automation_catalogue = cls(
            triggers=triggers,
            actions=actions,
            operators=operators,
            platform_events=platform_events,
        )

        board_automation_catalogue.additional_properties = d
        return board_automation_catalogue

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
