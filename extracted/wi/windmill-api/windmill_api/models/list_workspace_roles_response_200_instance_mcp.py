from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_workspace_roles_response_200_instance_mcp_additional_property import (
        ListWorkspaceRolesResponse200InstanceMcpAdditionalProperty,
    )


T = TypeVar("T", bound="ListWorkspaceRolesResponse200InstanceMcp")


@_attrs_define
class ListWorkspaceRolesResponse200InstanceMcp:
    """The instance's own MCP limit of each role that has one (EE). In `roles` a workspace override replaces it."""

    additional_properties: Dict[str, "ListWorkspaceRolesResponse200InstanceMcpAdditionalProperty"] = _attrs_field(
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
        from ..models.list_workspace_roles_response_200_instance_mcp_additional_property import (
            ListWorkspaceRolesResponse200InstanceMcpAdditionalProperty,
        )

        d = src_dict.copy()
        list_workspace_roles_response_200_instance_mcp = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = ListWorkspaceRolesResponse200InstanceMcpAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        list_workspace_roles_response_200_instance_mcp.additional_properties = additional_properties
        return list_workspace_roles_response_200_instance_mcp

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> "ListWorkspaceRolesResponse200InstanceMcpAdditionalProperty":
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: "ListWorkspaceRolesResponse200InstanceMcpAdditionalProperty") -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
