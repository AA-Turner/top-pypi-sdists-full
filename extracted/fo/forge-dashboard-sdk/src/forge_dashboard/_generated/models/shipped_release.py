from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
import datetime






T = TypeVar("T", bound="ShippedRelease")



@_attrs_define
class ShippedRelease:
    """ A release that names an issue or pull request in its notes.

        Attributes:
            tag (str):
            name (str): The release title. Empty when the forge has none.
            url (str): The release page on the forge.
            published_at (datetime.datetime):
            prerelease (bool):
     """

    tag: str
    name: str
    url: str
    published_at: datetime.datetime
    prerelease: bool





    def to_dict(self) -> dict[str, Any]:
        tag = self.tag

        name = self.name

        url = self.url

        published_at = self.published_at.isoformat()

        prerelease = self.prerelease


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "tag": tag,
            "name": name,
            "url": url,
            "publishedAt": published_at,
            "prerelease": prerelease,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tag = d.pop("tag")

        name = d.pop("name")

        url = d.pop("url")

        published_at = datetime.datetime.fromisoformat(d.pop("publishedAt"))




        prerelease = d.pop("prerelease")

        shipped_release = cls(
            tag=tag,
            name=name,
            url=url,
            published_at=published_at,
            prerelease=prerelease,
        )

        return shipped_release

