from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge






T = TypeVar("T", bound="ReleaseCountsRepositoriesItem")



@_attrs_define
class ReleaseCountsRepositoriesItem:
    """ 
        Attributes:
            forge (Forge):
            repo (str):
            count (int):
     """

    forge: Forge
    repo: str
    count: int





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        repo = self.repo

        count = self.count


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "forge": forge,
            "repo": repo,
            "count": count,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        count = d.pop("count")

        release_counts_repositories_item = cls(
            forge=forge,
            repo=repo,
            count=count,
        )

        return release_counts_repositories_item

