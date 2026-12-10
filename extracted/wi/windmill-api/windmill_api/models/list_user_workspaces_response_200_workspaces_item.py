from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_user_workspaces_response_200_workspaces_item_hub_type_0 import (
    ListUserWorkspacesResponse200WorkspacesItemHubType0,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_user_workspaces_response_200_workspaces_item_capabilities import (
        ListUserWorkspacesResponse200WorkspacesItemCapabilities,
    )
    from ..models.list_user_workspaces_response_200_workspaces_item_hub_type_1 import (
        ListUserWorkspacesResponse200WorkspacesItemHubType1,
    )
    from ..models.list_user_workspaces_response_200_workspaces_item_operator_settings import (
        ListUserWorkspacesResponse200WorkspacesItemOperatorSettings,
    )


T = TypeVar("T", bound="ListUserWorkspacesResponse200WorkspacesItem")


@_attrs_define
class ListUserWorkspacesResponse200WorkspacesItem:
    """
    Attributes:
        id (str):
        name (str):
        username (str):
        color (str):
        is_dev_workspace (bool):
        disabled (bool):
        role (str): The member's workspace role.
        capabilities (ListUserWorkspacesResponse200WorkspacesItemCapabilities):
        operator_settings (Union[Unset, None, ListUserWorkspacesResponse200WorkspacesItemOperatorSettings]):
        parent_workspace_id (Union[Unset, None, str]):
        dev_workspace_label (Union[Unset, None, str]): Environment label of the dev workspace, e.g. 'dev' or 'staging';
            null defaults to 'dev'
        created_by (Union[Unset, None, str]):
        is_service_account (Union[Unset, bool]): Whether this membership is a service account.
        hub (Union['ListUserWorkspacesResponse200WorkspacesItemHubType1',
            ListUserWorkspacesResponse200WorkspacesItemHubType0, Unset]): What members of a role without `code` may use from
            the Hub, applied only to a role that composes flows or apps or manages schedules or triggers. `all` is every
            integration at `write`, those the Hub adds later included, like a list with `*` at `write`; a list allows its
            integrations; `{}` allows nothing. Unset falls through to the layer below, and with none set the role allows
            nothing.
    """

    id: str
    name: str
    username: str
    color: str
    is_dev_workspace: bool
    disabled: bool
    role: str
    capabilities: "ListUserWorkspacesResponse200WorkspacesItemCapabilities"
    operator_settings: Union[Unset, None, "ListUserWorkspacesResponse200WorkspacesItemOperatorSettings"] = UNSET
    parent_workspace_id: Union[Unset, None, str] = UNSET
    dev_workspace_label: Union[Unset, None, str] = UNSET
    created_by: Union[Unset, None, str] = UNSET
    is_service_account: Union[Unset, bool] = UNSET
    hub: Union[
        "ListUserWorkspacesResponse200WorkspacesItemHubType1",
        ListUserWorkspacesResponse200WorkspacesItemHubType0,
        Unset,
    ] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        id = self.id
        name = self.name
        username = self.username
        color = self.color
        is_dev_workspace = self.is_dev_workspace
        disabled = self.disabled
        role = self.role
        capabilities = self.capabilities.to_dict()

        operator_settings: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.operator_settings, Unset):
            operator_settings = self.operator_settings.to_dict() if self.operator_settings else None

        parent_workspace_id = self.parent_workspace_id
        dev_workspace_label = self.dev_workspace_label
        created_by = self.created_by
        is_service_account = self.is_service_account
        hub: Union[Dict[str, Any], Unset, str]
        if isinstance(self.hub, Unset):
            hub = UNSET

        elif isinstance(self.hub, ListUserWorkspacesResponse200WorkspacesItemHubType0):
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
                "id": id,
                "name": name,
                "username": username,
                "color": color,
                "is_dev_workspace": is_dev_workspace,
                "disabled": disabled,
                "role": role,
                "capabilities": capabilities,
            }
        )
        if operator_settings is not UNSET:
            field_dict["operator_settings"] = operator_settings
        if parent_workspace_id is not UNSET:
            field_dict["parent_workspace_id"] = parent_workspace_id
        if dev_workspace_label is not UNSET:
            field_dict["dev_workspace_label"] = dev_workspace_label
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if is_service_account is not UNSET:
            field_dict["is_service_account"] = is_service_account
        if hub is not UNSET:
            field_dict["hub"] = hub

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_user_workspaces_response_200_workspaces_item_capabilities import (
            ListUserWorkspacesResponse200WorkspacesItemCapabilities,
        )
        from ..models.list_user_workspaces_response_200_workspaces_item_hub_type_1 import (
            ListUserWorkspacesResponse200WorkspacesItemHubType1,
        )
        from ..models.list_user_workspaces_response_200_workspaces_item_operator_settings import (
            ListUserWorkspacesResponse200WorkspacesItemOperatorSettings,
        )

        d = src_dict.copy()
        id = d.pop("id")

        name = d.pop("name")

        username = d.pop("username")

        color = d.pop("color")

        is_dev_workspace = d.pop("is_dev_workspace")

        disabled = d.pop("disabled")

        role = d.pop("role")

        capabilities = ListUserWorkspacesResponse200WorkspacesItemCapabilities.from_dict(d.pop("capabilities"))

        _operator_settings = d.pop("operator_settings", UNSET)
        operator_settings: Union[Unset, None, ListUserWorkspacesResponse200WorkspacesItemOperatorSettings]
        if _operator_settings is None:
            operator_settings = None
        elif isinstance(_operator_settings, Unset):
            operator_settings = UNSET
        else:
            operator_settings = ListUserWorkspacesResponse200WorkspacesItemOperatorSettings.from_dict(
                _operator_settings
            )

        parent_workspace_id = d.pop("parent_workspace_id", UNSET)

        dev_workspace_label = d.pop("dev_workspace_label", UNSET)

        created_by = d.pop("created_by", UNSET)

        is_service_account = d.pop("is_service_account", UNSET)

        def _parse_hub(
            data: object,
        ) -> Union[
            "ListUserWorkspacesResponse200WorkspacesItemHubType1",
            ListUserWorkspacesResponse200WorkspacesItemHubType0,
            Unset,
        ]:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                _hub_type_0 = data
                hub_type_0: Union[Unset, ListUserWorkspacesResponse200WorkspacesItemHubType0]
                if isinstance(_hub_type_0, Unset):
                    hub_type_0 = UNSET
                else:
                    hub_type_0 = ListUserWorkspacesResponse200WorkspacesItemHubType0(_hub_type_0)

                return hub_type_0
            except:  # noqa: E722
                pass
            if not isinstance(data, dict):
                raise TypeError()
            _hub_type_1 = data
            hub_type_1: Union[Unset, ListUserWorkspacesResponse200WorkspacesItemHubType1]
            if isinstance(_hub_type_1, Unset):
                hub_type_1 = UNSET
            else:
                hub_type_1 = ListUserWorkspacesResponse200WorkspacesItemHubType1.from_dict(_hub_type_1)

            return hub_type_1

        hub = _parse_hub(d.pop("hub", UNSET))

        list_user_workspaces_response_200_workspaces_item = cls(
            id=id,
            name=name,
            username=username,
            color=color,
            is_dev_workspace=is_dev_workspace,
            disabled=disabled,
            role=role,
            capabilities=capabilities,
            operator_settings=operator_settings,
            parent_workspace_id=parent_workspace_id,
            dev_workspace_label=dev_workspace_label,
            created_by=created_by,
            is_service_account=is_service_account,
            hub=hub,
        )

        list_user_workspaces_response_200_workspaces_item.additional_properties = d
        return list_user_workspaces_response_200_workspaces_item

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
