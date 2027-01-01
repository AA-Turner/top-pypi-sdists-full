from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="GitHubAppReplacement")



@_attrs_define
class GitHubAppReplacement:
    """ 
        Attributes:
            old_app_gone (bool): True once GitHub no longer knows the old app. The board then has no app in use.
            old_app_missing (bool): True while GitHub rejects the saved key or doesn't know the app and
                the board has not switched off it yet. `POST
                .../github/app/replacement/check` does that.
            owner (str): The login that owned the old app, and is to own the new one.
            owner_type (str): GitHub's kind for the owner. A client sends `owner` to the manifest
                request only for `Organization`, and treats another value as
                `User`.
            delete_url (str): The old app's Advanced page on GitHub, where it is deleted. Empty when its slug is not known.
            apps_url (str): The owner's list of GitHub Apps.
     """

    old_app_gone: bool
    old_app_missing: bool
    owner: str
    owner_type: str
    delete_url: str
    apps_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        old_app_gone = self.old_app_gone

        old_app_missing = self.old_app_missing

        owner = self.owner

        owner_type = self.owner_type

        delete_url = self.delete_url

        apps_url = self.apps_url


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "oldAppGone": old_app_gone,
            "oldAppMissing": old_app_missing,
            "owner": owner,
            "ownerType": owner_type,
            "deleteUrl": delete_url,
            "appsUrl": apps_url,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        old_app_gone = d.pop("oldAppGone")

        old_app_missing = d.pop("oldAppMissing")

        owner = d.pop("owner")

        owner_type = d.pop("ownerType")

        delete_url = d.pop("deleteUrl")

        apps_url = d.pop("appsUrl")

        git_hub_app_replacement = cls(
            old_app_gone=old_app_gone,
            old_app_missing=old_app_missing,
            owner=owner,
            owner_type=owner_type,
            delete_url=delete_url,
            apps_url=apps_url,
        )


        git_hub_app_replacement.additional_properties = d
        return git_hub_app_replacement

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
