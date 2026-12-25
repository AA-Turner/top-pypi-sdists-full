from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartDeployTrialBody")


@_attrs_define
class StartDeployTrialBody:
    """
    Attributes:
        git_url (str):  Example: https://github.com/acme/shop.
        git_ref (str | Unset): Branch, tag or commit to build; empty builds the repository's default branch.
    """

    git_url: str
    git_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        git_url = self.git_url

        git_ref = self.git_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "git_url": git_url,
            }
        )
        if git_ref is not UNSET:
            field_dict["git_ref"] = git_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        git_url = d.pop("git_url")

        git_ref = d.pop("git_ref", UNSET)

        start_deploy_trial_body = cls(
            git_url=git_url,
            git_ref=git_ref,
        )

        start_deploy_trial_body.additional_properties = d
        return start_deploy_trial_body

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
