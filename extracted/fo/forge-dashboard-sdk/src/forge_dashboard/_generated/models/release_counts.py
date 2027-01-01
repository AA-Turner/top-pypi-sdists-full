from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.release_counts_repositories_item import ReleaseCountsRepositoriesItem





T = TypeVar("T", bound="ReleaseCounts")



@_attrs_define
class ReleaseCounts:
    """ 
        Attributes:
            published (int):
            prerelease (int):
            github (int):
            forgejo (int):
            latest (int): What `latest=true` would list.
            repositories (list[ReleaseCountsRepositoriesItem]): Every repository with a release, by name.
     """

    published: int
    prerelease: int
    github: int
    forgejo: int
    latest: int
    repositories: list[ReleaseCountsRepositoriesItem]





    def to_dict(self) -> dict[str, Any]:
        from ..models.release_counts_repositories_item import ReleaseCountsRepositoriesItem # noqa: PLC0415
        published = self.published

        prerelease = self.prerelease

        github = self.github

        forgejo = self.forgejo

        latest = self.latest

        repositories = []
        for repositories_item_data in self.repositories:
            repositories_item = repositories_item_data.to_dict()
            repositories.append(repositories_item)




        field_dict: dict[str, Any] = {}

        field_dict.update({
            "published": published,
            "prerelease": prerelease,
            "github": github,
            "forgejo": forgejo,
            "latest": latest,
            "repositories": repositories,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.release_counts_repositories_item import ReleaseCountsRepositoriesItem # noqa: PLC0415
        d = dict(src_dict)
        published = d.pop("published")

        prerelease = d.pop("prerelease")

        github = d.pop("github")

        forgejo = d.pop("forgejo")

        latest = d.pop("latest")

        repositories = []
        _repositories = d.pop("repositories")
        for repositories_item_data in (_repositories):
            repositories_item = ReleaseCountsRepositoriesItem.from_dict(repositories_item_data)



            repositories.append(repositories_item)


        release_counts = cls(
            published=published,
            prerelease=prerelease,
            github=github,
            forgejo=forgejo,
            latest=latest,
            repositories=repositories,
        )

        return release_counts

