from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.git_hub_app_permission import GitHubAppPermission





T = TypeVar("T", bound="GitHubAppInstallation")



@_attrs_define
class GitHubAppInstallation:
    """ 
        Attributes:
            id (int):
            account_login (str): The account or organization; empty when never recorded.
            settings_url (str): The installation's settings page on GitHub, where a permission change is accepted; empty
                when the installation could not be read.
            missing_permissions (list[GitHubAppPermission] | None): Null means they could not be checked; an empty list
                means nothing is missing.
     """

    id: int
    account_login: str
    settings_url: str
    missing_permissions: list[GitHubAppPermission] | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.git_hub_app_permission import GitHubAppPermission # noqa: PLC0415
        id = self.id

        account_login = self.account_login

        settings_url = self.settings_url

        missing_permissions: list[dict[str, Any]] | None
        if isinstance(self.missing_permissions, list):
            missing_permissions = []
            for missing_permissions_type_0_item_data in self.missing_permissions:
                missing_permissions_type_0_item = missing_permissions_type_0_item_data.to_dict()
                missing_permissions.append(missing_permissions_type_0_item)


        else:
            missing_permissions = self.missing_permissions


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "id": id,
            "accountLogin": account_login,
            "settingsUrl": settings_url,
            "missingPermissions": missing_permissions,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_app_permission import GitHubAppPermission # noqa: PLC0415
        d = dict(src_dict)
        id = d.pop("id")

        account_login = d.pop("accountLogin")

        settings_url = d.pop("settingsUrl")

        def _parse_missing_permissions(data: object) -> list[GitHubAppPermission] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                missing_permissions_type_0 = []
                _missing_permissions_type_0 = data
                for missing_permissions_type_0_item_data in (_missing_permissions_type_0):
                    missing_permissions_type_0_item = GitHubAppPermission.from_dict(missing_permissions_type_0_item_data)



                    missing_permissions_type_0.append(missing_permissions_type_0_item)

                return missing_permissions_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[GitHubAppPermission] | None, data)

        missing_permissions = _parse_missing_permissions(d.pop("missingPermissions"))


        git_hub_app_installation = cls(
            id=id,
            account_login=account_login,
            settings_url=settings_url,
            missing_permissions=missing_permissions,
        )


        git_hub_app_installation.additional_properties = d
        return git_hub_app_installation

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
