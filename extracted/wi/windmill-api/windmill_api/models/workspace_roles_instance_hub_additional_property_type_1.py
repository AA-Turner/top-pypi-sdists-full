from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workspace_roles_instance_hub_additional_property_type_1_additional_property import (
    WorkspaceRolesInstanceHubAdditionalPropertyType1AdditionalProperty,
)

T = TypeVar("T", bound="WorkspaceRolesInstanceHubAdditionalPropertyType1")


@_attrs_define
class WorkspaceRolesInstanceHubAdditionalPropertyType1:
    """Hub integrations (lowercased) with the level allowed. The `*` key sets the level of every integration the list does
    not name, those the Hub adds later included; without it, they get nothing. A key may not contain `/`.

    """

    additional_properties: Dict[str, WorkspaceRolesInstanceHubAdditionalPropertyType1AdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> Dict[str, Any]:
        field_dict: Dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.value

        field_dict.update({})

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        workspace_roles_instance_hub_additional_property_type_1 = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = WorkspaceRolesInstanceHubAdditionalPropertyType1AdditionalProperty(prop_dict)

            additional_properties[prop_name] = additional_property

        workspace_roles_instance_hub_additional_property_type_1.additional_properties = additional_properties
        return workspace_roles_instance_hub_additional_property_type_1

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> WorkspaceRolesInstanceHubAdditionalPropertyType1AdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: WorkspaceRolesInstanceHubAdditionalPropertyType1AdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
