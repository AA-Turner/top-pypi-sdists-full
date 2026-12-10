from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_workspace_roles_response_200_roles_item_hub_type_0 import (
    ListWorkspaceRolesResponse200RolesItemHubType0,
)
from ..models.list_workspace_roles_response_200_roles_item_source import ListWorkspaceRolesResponse200RolesItemSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_workspace_roles_response_200_roles_item_capabilities import (
        ListWorkspaceRolesResponse200RolesItemCapabilities,
    )
    from ..models.list_workspace_roles_response_200_roles_item_hub_type_1 import (
        ListWorkspaceRolesResponse200RolesItemHubType1,
    )
    from ..models.list_workspace_roles_response_200_roles_item_mcp import ListWorkspaceRolesResponse200RolesItemMcp


T = TypeVar("T", bound="ListWorkspaceRolesResponse200RolesItem")


@_attrs_define
class ListWorkspaceRolesResponse200RolesItem:
    """
    Attributes:
        name (str):
        label (str):
        capabilities (ListWorkspaceRolesResponse200RolesItemCapabilities):
        source (ListWorkspaceRolesResponse200RolesItemSource):
        overridden (bool):
        mcp (Union[Unset, ListWorkspaceRolesResponse200RolesItemMcp]): The most a role's members may do through MCP,
            whatever their token grants. Unset falls through to the layer below.
        hub (Union['ListWorkspaceRolesResponse200RolesItemHubType1', ListWorkspaceRolesResponse200RolesItemHubType0,
            Unset]): What members of a role without `code` may use from the Hub, applied only to a role that composes flows
            or apps or manages schedules or triggers. `all` is every integration at `write`, those the Hub adds later
            included, like a list with `*` at `write`; a list allows its integrations; `{}` allows nothing. Unset falls
            through to the layer below, and with none set the role allows nothing.
    """

    name: str
    label: str
    capabilities: "ListWorkspaceRolesResponse200RolesItemCapabilities"
    source: ListWorkspaceRolesResponse200RolesItemSource
    overridden: bool
    mcp: Union[Unset, "ListWorkspaceRolesResponse200RolesItemMcp"] = UNSET
    hub: Union[
        "ListWorkspaceRolesResponse200RolesItemHubType1", ListWorkspaceRolesResponse200RolesItemHubType0, Unset
    ] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        name = self.name
        label = self.label
        capabilities = self.capabilities.to_dict()

        source = self.source.value

        overridden = self.overridden
        mcp: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.mcp, Unset):
            mcp = self.mcp.to_dict()

        hub: Union[Dict[str, Any], Unset, str]
        if isinstance(self.hub, Unset):
            hub = UNSET

        elif isinstance(self.hub, ListWorkspaceRolesResponse200RolesItemHubType0):
            hub = UNSET
            if not isinstance(self.hub, Unset):
                hub = self.hub.value

        else:
            hub = UNSET
            if not isinstance(self.hub, Unset):
                hub = self.hub.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "label": label,
                "capabilities": capabilities,
                "source": source,
                "overridden": overridden,
            }
        )
        if mcp is not UNSET:
            field_dict["mcp"] = mcp
        if hub is not UNSET:
            field_dict["hub"] = hub

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_workspace_roles_response_200_roles_item_capabilities import (
            ListWorkspaceRolesResponse200RolesItemCapabilities,
        )
        from ..models.list_workspace_roles_response_200_roles_item_hub_type_1 import (
            ListWorkspaceRolesResponse200RolesItemHubType1,
        )
        from ..models.list_workspace_roles_response_200_roles_item_mcp import ListWorkspaceRolesResponse200RolesItemMcp

        d = src_dict.copy()
        name = d.pop("name")

        label = d.pop("label")

        capabilities = ListWorkspaceRolesResponse200RolesItemCapabilities.from_dict(d.pop("capabilities"))

        source = ListWorkspaceRolesResponse200RolesItemSource(d.pop("source"))

        overridden = d.pop("overridden")

        _mcp = d.pop("mcp", UNSET)
        mcp: Union[Unset, ListWorkspaceRolesResponse200RolesItemMcp]
        if isinstance(_mcp, Unset):
            mcp = UNSET
        else:
            mcp = ListWorkspaceRolesResponse200RolesItemMcp.from_dict(_mcp)

        def _parse_hub(
            data: object,
        ) -> Union[
            "ListWorkspaceRolesResponse200RolesItemHubType1", ListWorkspaceRolesResponse200RolesItemHubType0, Unset
        ]:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                _hub_type_0 = data
                hub_type_0: Union[Unset, ListWorkspaceRolesResponse200RolesItemHubType0]
                if isinstance(_hub_type_0, Unset):
                    hub_type_0 = UNSET
                else:
                    hub_type_0 = ListWorkspaceRolesResponse200RolesItemHubType0(_hub_type_0)

                return hub_type_0
            except:  # noqa: E722
                pass
            if not isinstance(data, dict):
                raise TypeError()
            _hub_type_1 = data
            hub_type_1: Union[Unset, ListWorkspaceRolesResponse200RolesItemHubType1]
            if isinstance(_hub_type_1, Unset):
                hub_type_1 = UNSET
            else:
                hub_type_1 = ListWorkspaceRolesResponse200RolesItemHubType1.from_dict(_hub_type_1)

            return hub_type_1

        hub = _parse_hub(d.pop("hub", UNSET))

        list_workspace_roles_response_200_roles_item = cls(
            name=name,
            label=label,
            capabilities=capabilities,
            source=source,
            overridden=overridden,
            mcp=mcp,
            hub=hub,
        )

        list_workspace_roles_response_200_roles_item.additional_properties = d
        return list_workspace_roles_response_200_roles_item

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
