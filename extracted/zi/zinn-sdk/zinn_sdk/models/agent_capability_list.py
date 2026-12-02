from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_capability import AgentCapability
    from ..models.platform_ai_budget import PlatformAiBudget


T = TypeVar("T", bound="AgentCapabilityList")


@_attrs_define
class AgentCapabilityList:
    """
    Attributes:
        data (list[AgentCapability]):
        budget (PlatformAiBudget): What the PLATFORM's own AI work may spend today, and what is left of it. It rides on
            the capabilities response because the screen showing the ladder is the screen where somebody asks the agent a
            question — a budget you only discover by being refused is one nobody can plan around.
    """

    data: list[AgentCapability]
    budget: PlatformAiBudget
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        budget = self.budget.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "budget": budget,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_capability import AgentCapability  # noqa: PLC0415
        from ..models.platform_ai_budget import PlatformAiBudget  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AgentCapability.from_dict(data_item_data)

            data.append(data_item)

        budget = PlatformAiBudget.from_dict(d.pop("budget"))

        agent_capability_list = cls(
            data=data,
            budget=budget,
        )

        agent_capability_list.additional_properties = d
        return agent_capability_list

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
