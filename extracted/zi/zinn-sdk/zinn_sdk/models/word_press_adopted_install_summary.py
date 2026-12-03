from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressAdoptedInstallSummary")


@_attrs_define
class WordPressAdoptedInstallSummary:
    """One adopted sub-folder WordPress copy, as the fleet manager lists it.

    Attributes:
        id (UUID):
        path (str): The folder, relative to the document root.
        version (str): WordPress version when adopted, or empty.
        site_url (str): The copy's address when adopted, or empty.
    """

    id: UUID
    path: str
    version: str
    site_url: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        path = self.path

        version = self.version

        site_url = self.site_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "path": path,
                "version": version,
                "site_url": site_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        path = d.pop("path")

        version = d.pop("version")

        site_url = d.pop("site_url")

        word_press_adopted_install_summary = cls(
            id=id,
            path=path,
            version=version,
            site_url=site_url,
        )

        return word_press_adopted_install_summary
