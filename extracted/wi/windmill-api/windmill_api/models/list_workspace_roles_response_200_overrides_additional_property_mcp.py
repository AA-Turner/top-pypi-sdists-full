from typing import Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_workspace_roles_response_200_overrides_additional_property_mcp_access import (
    ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcpAccess,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcp")


@_attrs_define
class ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcp:
    """The most a role's members may do through MCP, whatever their token grants. Unset falls through to the layer below.

    Attributes:
        access (ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcpAccess): `follow_role` sets no limit, and
            lifts the instance's when a workspace states it. `runnables` offers the listed scripts and flows as tools and
            nothing else, and is only accepted in a workspace's overrides.
        scripts (Union[Unset, List[str]]): With `runnables`, script paths, `*` or an exact path or a `<prefix>/*`
            subtree.
        flows (Union[Unset, List[str]]): With `runnables`, flow paths, as for scripts.
        instructions (Union[Unset, str]): With `runnables`, sent to the AI client when it connects, after the server's
            own instructions. A request to the model, not a permission.
    """

    access: ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcpAccess
    scripts: Union[Unset, List[str]] = UNSET
    flows: Union[Unset, List[str]] = UNSET
    instructions: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        access = self.access.value

        scripts: Union[Unset, List[str]] = UNSET
        if not isinstance(self.scripts, Unset):
            scripts = self.scripts

        flows: Union[Unset, List[str]] = UNSET
        if not isinstance(self.flows, Unset):
            flows = self.flows

        instructions = self.instructions

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "access": access,
            }
        )
        if scripts is not UNSET:
            field_dict["scripts"] = scripts
        if flows is not UNSET:
            field_dict["flows"] = flows
        if instructions is not UNSET:
            field_dict["instructions"] = instructions

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        access = ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcpAccess(d.pop("access"))

        scripts = cast(List[str], d.pop("scripts", UNSET))

        flows = cast(List[str], d.pop("flows", UNSET))

        instructions = d.pop("instructions", UNSET)

        list_workspace_roles_response_200_overrides_additional_property_mcp = cls(
            access=access,
            scripts=scripts,
            flows=flows,
            instructions=instructions,
        )

        list_workspace_roles_response_200_overrides_additional_property_mcp.additional_properties = d
        return list_workspace_roles_response_200_overrides_additional_property_mcp

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
