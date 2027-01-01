from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.git_hub_app_permission_granted import GitHubAppPermissionGranted
from ..models.git_hub_app_permission_required import GitHubAppPermissionRequired






T = TypeVar("T", bound="GitHubAppPermission")



@_attrs_define
class GitHubAppPermission:
    """ 
        Attributes:
            name (str): GitHub's own name, such as `pull_requests`.
            required (GitHubAppPermissionRequired):
            granted (GitHubAppPermissionGranted):
            optional (bool):
     """

    name: str
    required: GitHubAppPermissionRequired
    granted: GitHubAppPermissionGranted
    optional: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        name = self.name

        required = self.required.value

        granted = self.granted.value

        optional = self.optional


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "required": required,
            "granted": granted,
            "optional": optional,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        required = GitHubAppPermissionRequired(d.pop("required"))




        granted = GitHubAppPermissionGranted(d.pop("granted"))




        optional = d.pop("optional")

        git_hub_app_permission = cls(
            name=name,
            required=required,
            granted=granted,
            optional=optional,
        )


        git_hub_app_permission.additional_properties = d
        return git_hub_app_permission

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
