from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.role_definition_hub_type_0 import RoleDefinitionHubType0
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.role_definition_capabilities import RoleDefinitionCapabilities
    from ..models.role_definition_hub_type_1 import RoleDefinitionHubType1
    from ..models.role_definition_mcp import RoleDefinitionMcp


T = TypeVar("T", bound="RoleDefinition")


@_attrs_define
class RoleDefinition:
    """One entry of the `workspace_roles` instance setting.

    Attributes:
        name (str):
        label (Union[Unset, str]):
        capabilities (Union[Unset, RoleDefinitionCapabilities]): A partial RoleCapabilities; an unset key falls through
            to the layer below.
        mcp (Union[Unset, RoleDefinitionMcp]): The most a role's members may do through MCP, whatever their token
            grants. Unset falls through to the layer below.
        hub (Union['RoleDefinitionHubType1', RoleDefinitionHubType0, Unset]): What members of a role without `code` may
            use from the Hub, applied only to a role that composes flows or apps or manages schedules or triggers. `all` is
            every integration at `write`, those the Hub adds later included, like a list with `*` at `write`; a list allows
            its integrations; `{}` allows nothing. Unset falls through to the layer below, and with none set the role allows
            nothing.
    """

    name: str
    label: Union[Unset, str] = UNSET
    capabilities: Union[Unset, "RoleDefinitionCapabilities"] = UNSET
    mcp: Union[Unset, "RoleDefinitionMcp"] = UNSET
    hub: Union["RoleDefinitionHubType1", RoleDefinitionHubType0, Unset] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        name = self.name
        label = self.label
        capabilities: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.capabilities, Unset):
            capabilities = self.capabilities.to_dict()

        mcp: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.mcp, Unset):
            mcp = self.mcp.to_dict()

        hub: Union[Dict[str, Any], Unset, str]
        if isinstance(self.hub, Unset):
            hub = UNSET

        elif isinstance(self.hub, RoleDefinitionHubType0):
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
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if capabilities is not UNSET:
            field_dict["capabilities"] = capabilities
        if mcp is not UNSET:
            field_dict["mcp"] = mcp
        if hub is not UNSET:
            field_dict["hub"] = hub

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.role_definition_capabilities import RoleDefinitionCapabilities
        from ..models.role_definition_hub_type_1 import RoleDefinitionHubType1
        from ..models.role_definition_mcp import RoleDefinitionMcp

        d = src_dict.copy()
        name = d.pop("name")

        label = d.pop("label", UNSET)

        _capabilities = d.pop("capabilities", UNSET)
        capabilities: Union[Unset, RoleDefinitionCapabilities]
        if isinstance(_capabilities, Unset):
            capabilities = UNSET
        else:
            capabilities = RoleDefinitionCapabilities.from_dict(_capabilities)

        _mcp = d.pop("mcp", UNSET)
        mcp: Union[Unset, RoleDefinitionMcp]
        if isinstance(_mcp, Unset):
            mcp = UNSET
        else:
            mcp = RoleDefinitionMcp.from_dict(_mcp)

        def _parse_hub(data: object) -> Union["RoleDefinitionHubType1", RoleDefinitionHubType0, Unset]:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                _hub_type_0 = data
                hub_type_0: Union[Unset, RoleDefinitionHubType0]
                if isinstance(_hub_type_0, Unset):
                    hub_type_0 = UNSET
                else:
                    hub_type_0 = RoleDefinitionHubType0(_hub_type_0)

                return hub_type_0
            except:  # noqa: E722
                pass
            if not isinstance(data, dict):
                raise TypeError()
            _hub_type_1 = data
            hub_type_1: Union[Unset, RoleDefinitionHubType1]
            if isinstance(_hub_type_1, Unset):
                hub_type_1 = UNSET
            else:
                hub_type_1 = RoleDefinitionHubType1.from_dict(_hub_type_1)

            return hub_type_1

        hub = _parse_hub(d.pop("hub", UNSET))

        role_definition = cls(
            name=name,
            label=label,
            capabilities=capabilities,
            mcp=mcp,
            hub=hub,
        )

        role_definition.additional_properties = d
        return role_definition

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
