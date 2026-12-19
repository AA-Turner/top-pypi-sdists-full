from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.flow_preview_agent_overrides_additional_property import FlowPreviewAgentOverridesAdditionalProperty


T = TypeVar("T", bound="FlowPreviewAgentOverrides")


@_attrs_define
class FlowPreviewAgentOverrides:
    """AI agents to run in place of the ones the flow's steps link, by agent path. Each value is the agent's configuration,
    as the agent's editor saves it. Applied before `use_drafts`, so a step linking an agent sent here does not take that
    agent's draft.

    """

    additional_properties: Dict[str, "FlowPreviewAgentOverridesAdditionalProperty"] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> Dict[str, Any]:
        pass

        field_dict: Dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        field_dict.update({})

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.flow_preview_agent_overrides_additional_property import (
            FlowPreviewAgentOverridesAdditionalProperty,
        )

        d = src_dict.copy()
        flow_preview_agent_overrides = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = FlowPreviewAgentOverridesAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        flow_preview_agent_overrides.additional_properties = additional_properties
        return flow_preview_agent_overrides

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> "FlowPreviewAgentOverridesAdditionalProperty":
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: "FlowPreviewAgentOverridesAdditionalProperty") -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
