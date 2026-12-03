from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdoptedWordPressInstall")


@_attrs_define
class AdoptedWordPressInstall:
    """A sub-folder WordPress copy managed here.

    Attributes:
        id (UUID):
        site_id (UUID):
        path (str):  Example: blog.
        version (str): The WordPress version when it was adopted, or empty.
        site_url (str): The copy's address when it was adopted, or empty.
        adopted_at (datetime.datetime):
    """

    id: UUID
    site_id: UUID
    path: str
    version: str
    site_url: str
    adopted_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        path = self.path

        version = self.version

        site_url = self.site_url

        adopted_at = self.adopted_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "siteId": site_id,
                "path": path,
                "version": version,
                "siteUrl": site_url,
                "adoptedAt": adopted_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("siteId"))

        path = d.pop("path")

        version = d.pop("version")

        site_url = d.pop("siteUrl")

        adopted_at = datetime.datetime.fromisoformat(d.pop("adoptedAt"))

        adopted_word_press_install = cls(
            id=id,
            site_id=site_id,
            path=path,
            version=version,
            site_url=site_url,
            adopted_at=adopted_at,
        )

        return adopted_word_press_install
