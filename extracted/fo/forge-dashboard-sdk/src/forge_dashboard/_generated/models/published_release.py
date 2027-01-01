from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from typing import cast
import datetime






T = TypeVar("T", bound="PublishedRelease")



@_attrs_define
class PublishedRelease:
    """ 
        Attributes:
            forge (Forge):
            repo (str): "owner/repo".
            id (int): The forge's id for the release, which stays when its tag changes.
            tag (str):
            name (str): The release's title, empty when it has none.
            url (str):
            published_at (datetime.datetime):
            prerelease (bool):
            latest (bool):
            summary (str): The first line of text in the notes, empty when there is none.
     """

    forge: Forge
    repo: str
    id: int
    tag: str
    name: str
    url: str
    published_at: datetime.datetime
    prerelease: bool
    latest: bool
    summary: str





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        repo = self.repo

        id = self.id

        tag = self.tag

        name = self.name

        url = self.url

        published_at = self.published_at.isoformat()

        prerelease = self.prerelease

        latest = self.latest

        summary = self.summary


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "forge": forge,
            "repo": repo,
            "id": id,
            "tag": tag,
            "name": name,
            "url": url,
            "publishedAt": published_at,
            "prerelease": prerelease,
            "latest": latest,
            "summary": summary,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        id = d.pop("id")

        tag = d.pop("tag")

        name = d.pop("name")

        url = d.pop("url")

        published_at = datetime.datetime.fromisoformat(d.pop("publishedAt"))




        prerelease = d.pop("prerelease")

        latest = d.pop("latest")

        summary = d.pop("summary")

        published_release = cls(
            forge=forge,
            repo=repo,
            id=id,
            tag=tag,
            name=name,
            url=url,
            published_at=published_at,
            prerelease=prerelease,
            latest=latest,
            summary=summary,
        )

        return published_release

