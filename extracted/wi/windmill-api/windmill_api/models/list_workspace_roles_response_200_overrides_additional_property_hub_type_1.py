from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_workspace_roles_response_200_overrides_additional_property_hub_type_1_additional_property import (
    ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1AdditionalProperty,
)

T = TypeVar("T", bound="ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1")


@_attrs_define
class ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1:
    """Hub integrations (lowercased) with the level allowed. The `*` key sets the level of every integration the list does
    not name, those the Hub adds later included; without it, they get nothing. A key may not contain `/`.

    """

    additional_properties: Dict[
        str, ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1AdditionalProperty
    ] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        field_dict: Dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.value

        field_dict.update({})

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        list_workspace_roles_response_200_overrides_additional_property_hub_type_1 = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1AdditionalProperty(
                prop_dict
            )

            additional_properties[prop_name] = additional_property

        list_workspace_roles_response_200_overrides_additional_property_hub_type_1.additional_properties = (
            additional_properties
        )
        return list_workspace_roles_response_200_overrides_additional_property_hub_type_1

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(
        self, key: str
    ) -> ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1AdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(
        self, key: str, value: ListWorkspaceRolesResponse200OverridesAdditionalPropertyHubType1AdditionalProperty
    ) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
