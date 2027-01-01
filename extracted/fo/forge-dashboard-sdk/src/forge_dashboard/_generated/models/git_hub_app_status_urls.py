from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="GitHubAppStatusUrls")



@_attrs_define
class GitHubAppStatusUrls:
    """ 
        Attributes:
            homepage (str): The board's origin, for the app's homepage URL.
            callback (str): The app's user authorization callback URL.
            setup (str): The app's setup URL, with "Redirect on update" on.
     """

    homepage: str
    callback: str
    setup: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        homepage = self.homepage

        callback = self.callback

        setup = self.setup


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "homepage": homepage,
            "callback": callback,
            "setup": setup,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        homepage = d.pop("homepage")

        callback = d.pop("callback")

        setup = d.pop("setup")

        git_hub_app_status_urls = cls(
            homepage=homepage,
            callback=callback,
            setup=setup,
        )


        git_hub_app_status_urls.additional_properties = d
        return git_hub_app_status_urls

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
