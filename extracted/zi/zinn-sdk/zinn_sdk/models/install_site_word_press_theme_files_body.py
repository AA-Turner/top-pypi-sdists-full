from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define

from .. import types
from ..types import UNSET, File, Unset

T = TypeVar("T", bound="InstallSiteWordPressThemeFilesBody")


@_attrs_define
class InstallSiteWordPressThemeFilesBody:
    """
    Attributes:
        file (File): The theme zip, up to 256 MB. Streamed to disk on receipt, never held in memory; one byte over the
            limit is refused `413` with a sentence that states it.
        activate (bool | Unset):  Default: False.
    """

    file: File
    activate: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        file = self.file.to_tuple()

        activate = self.activate

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "file": file,
            }
        )
        if activate is not UNSET:
            field_dict["activate"] = activate

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("file", self.file.to_tuple()))

        if not isinstance(self.activate, Unset):
            files.append(("activate", (None, str(self.activate).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        file = File(payload=BytesIO(d.pop("file")))

        activate = d.pop("activate", UNSET)

        install_site_word_press_theme_files_body = cls(
            file=file,
            activate=activate,
        )

        return install_site_word_press_theme_files_body
