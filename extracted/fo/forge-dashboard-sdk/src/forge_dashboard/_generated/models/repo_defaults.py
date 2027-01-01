from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="RepoDefaults")



@_attrs_define
class RepoDefaults:
    """ The value of each per-repo automation control for a repo with no
    choice of its own (PUT /api/v1/repos/defaults).

        Attributes:
            auto_update_branch (bool):
            rebase_bots (bool):
     """

    auto_update_branch: bool
    rebase_bots: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        auto_update_branch = self.auto_update_branch

        rebase_bots = self.rebase_bots


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "autoUpdateBranch": auto_update_branch,
            "rebaseBots": rebase_bots,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_update_branch = d.pop("autoUpdateBranch")

        rebase_bots = d.pop("rebaseBots")

        repo_defaults = cls(
            auto_update_branch=auto_update_branch,
            rebase_bots=rebase_bots,
        )


        repo_defaults.additional_properties = d
        return repo_defaults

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
