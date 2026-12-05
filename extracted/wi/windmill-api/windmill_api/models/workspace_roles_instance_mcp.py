from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.workspace_roles_instance_mcp_additional_property import WorkspaceRolesInstanceMcpAdditionalProperty


T = TypeVar("T", bound="WorkspaceRolesInstanceMcp")


@_attrs_define
class WorkspaceRolesInstanceMcp:
    """The instance's own MCP limit of each role that has one (EE). In `roles` a workspace override replaces it."""

    additional_properties: Dict[str, "WorkspaceRolesInstanceMcpAdditionalProperty"] = _attrs_field(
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
        from ..models.workspace_roles_instance_mcp_additional_property import (
            WorkspaceRolesInstanceMcpAdditionalProperty,
        )

        d = src_dict.copy()
        workspace_roles_instance_mcp = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = WorkspaceRolesInstanceMcpAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        workspace_roles_instance_mcp.additional_properties = additional_properties
        return workspace_roles_instance_mcp

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> "WorkspaceRolesInstanceMcpAdditionalProperty":
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: "WorkspaceRolesInstanceMcpAdditionalProperty") -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
