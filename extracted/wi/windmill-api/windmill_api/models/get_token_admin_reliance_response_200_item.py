from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_token_admin_reliance_response_200_item_assets_item import (
        GetTokenAdminRelianceResponse200ItemAssetsItem,
    )


T = TypeVar("T", bound="GetTokenAdminRelianceResponse200Item")


@_attrs_define
class GetTokenAdminRelianceResponse200Item:
    """
    Attributes:
        workspace_id (str):
        username (str): the caller's username in the workspace
        folders (List[str]): folders within the scopes the caller cannot read, or write to when `folders_write` (first
            50)
        folders_total (int):
        folders_write (bool): the folders are ones the caller cannot write to (the token can change items),
            rather than ones they cannot read
        other_users_items (int): items under other users' paths not shared with the caller
        assets (List['GetTokenAdminRelianceResponse200ItemAssetsItem']): resources the runnables named by the scopes
            reference
        admin_only (List[str]): admin-only actions the scopes allow
    """

    workspace_id: str
    username: str
    folders: List[str]
    folders_total: int
    folders_write: bool
    other_users_items: int
    assets: List["GetTokenAdminRelianceResponse200ItemAssetsItem"]
    admin_only: List[str]
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        workspace_id = self.workspace_id
        username = self.username
        folders = self.folders

        folders_total = self.folders_total
        folders_write = self.folders_write
        other_users_items = self.other_users_items
        assets = []
        for assets_item_data in self.assets:
            assets_item = assets_item_data.to_dict()

            assets.append(assets_item)

        admin_only = self.admin_only

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workspace_id": workspace_id,
                "username": username,
                "folders": folders,
                "folders_total": folders_total,
                "folders_write": folders_write,
                "other_users_items": other_users_items,
                "assets": assets,
                "admin_only": admin_only,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_token_admin_reliance_response_200_item_assets_item import (
            GetTokenAdminRelianceResponse200ItemAssetsItem,
        )

        d = src_dict.copy()
        workspace_id = d.pop("workspace_id")

        username = d.pop("username")

        folders = cast(List[str], d.pop("folders"))

        folders_total = d.pop("folders_total")

        folders_write = d.pop("folders_write")

        other_users_items = d.pop("other_users_items")

        assets = []
        _assets = d.pop("assets")
        for assets_item_data in _assets:
            assets_item = GetTokenAdminRelianceResponse200ItemAssetsItem.from_dict(assets_item_data)

            assets.append(assets_item)

        admin_only = cast(List[str], d.pop("admin_only"))

        get_token_admin_reliance_response_200_item = cls(
            workspace_id=workspace_id,
            username=username,
            folders=folders,
            folders_total=folders_total,
            folders_write=folders_write,
            other_users_items=other_users_items,
            assets=assets,
            admin_only=admin_only,
        )

        get_token_admin_reliance_response_200_item.additional_properties = d
        return get_token_admin_reliance_response_200_item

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
