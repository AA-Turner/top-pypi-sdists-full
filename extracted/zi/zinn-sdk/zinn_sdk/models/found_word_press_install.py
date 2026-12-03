from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="FoundWordPressInstall")


@_attrs_define
class FoundWordPressInstall:
    """One WordPress copy in a sub-folder of the site's document root.

    Attributes:
        path (str): The folder, relative to the document root, with no leading slash. Example: blog.
        version (str): The WordPress version, or empty when it could not be read. Example: 6.8.3.
        site_url (str): The copy's own address setting, or empty when it could not be read. Example:
            https://example.com/blog.
        install_id (None | UUID): The adopted copy's id when it is already managed here, else null.
    """

    path: str
    version: str
    site_url: str
    install_id: None | UUID

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        version = self.version

        site_url = self.site_url

        install_id: None | str
        if isinstance(self.install_id, UUID):
            install_id = str(self.install_id)
        else:
            install_id = self.install_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "version": version,
                "siteUrl": site_url,
                "installId": install_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        version = d.pop("version")

        site_url = d.pop("siteUrl")

        def _parse_install_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                install_id_type_0 = UUID(data)

                return install_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        install_id = _parse_install_id(d.pop("installId"))

        found_word_press_install = cls(
            path=path,
            version=version,
            site_url=site_url,
            install_id=install_id,
        )

        return found_word_press_install
