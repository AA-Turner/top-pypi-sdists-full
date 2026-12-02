from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent import Agent
    from ..models.agent_app import AgentApp
    from ..models.agent_plan_offer import AgentPlanOffer
    from ..models.agent_slot import AgentSlot


T = TypeVar("T", bound="AgentList")


@_attrs_define
class AgentList:
    """
    Attributes:
        agents (list[Agent]):
        free_slots (list[AgentSlot]):
        apps (list[AgentApp]):
        plans (list[AgentPlanOffer]):
        trial_available (bool):
        open_ (bool):
    """

    agents: list[Agent]
    free_slots: list[AgentSlot]
    apps: list[AgentApp]
    plans: list[AgentPlanOffer]
    trial_available: bool
    open_: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        agents = []
        for agents_item_data in self.agents:
            agents_item = agents_item_data.to_dict()
            agents.append(agents_item)

        free_slots = []
        for free_slots_item_data in self.free_slots:
            free_slots_item = free_slots_item_data.to_dict()
            free_slots.append(free_slots_item)

        apps = []
        for apps_item_data in self.apps:
            apps_item = apps_item_data.to_dict()
            apps.append(apps_item)

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        trial_available = self.trial_available

        open_ = self.open_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "agents": agents,
                "free_slots": free_slots,
                "apps": apps,
                "plans": plans,
                "trial_available": trial_available,
                "open": open_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent import Agent  # noqa: PLC0415
        from ..models.agent_app import AgentApp  # noqa: PLC0415
        from ..models.agent_plan_offer import AgentPlanOffer  # noqa: PLC0415
        from ..models.agent_slot import AgentSlot  # noqa: PLC0415

        d = dict(src_dict)
        agents = []
        _agents = d.pop("agents")
        for agents_item_data in _agents:
            agents_item = Agent.from_dict(agents_item_data)

            agents.append(agents_item)

        free_slots = []
        _free_slots = d.pop("free_slots")
        for free_slots_item_data in _free_slots:
            free_slots_item = AgentSlot.from_dict(free_slots_item_data)

            free_slots.append(free_slots_item)

        apps = []
        _apps = d.pop("apps")
        for apps_item_data in _apps:
            apps_item = AgentApp.from_dict(apps_item_data)

            apps.append(apps_item)

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = AgentPlanOffer.from_dict(plans_item_data)

            plans.append(plans_item)

        trial_available = d.pop("trial_available")

        open_ = d.pop("open")

        agent_list = cls(
            agents=agents,
            free_slots=free_slots,
            apps=apps,
            plans=plans,
            trial_available=trial_available,
            open_=open_,
        )

        agent_list.additional_properties = d
        return agent_list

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
