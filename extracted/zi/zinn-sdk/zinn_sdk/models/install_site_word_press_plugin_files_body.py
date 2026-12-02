from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define

from .. import types
from ..types import UNSET, File, Unset

T = TypeVar("T", bound="InstallSiteWordPressPluginFilesBody")


@_attrs_define
class InstallSiteWordPressPluginFilesBody:
    """
    Attributes:
        file (File): The plugin zip, **up to 256 MB**. Streamed to a temporary file as it arrives (never held in memory)
            and to the server in bounded chunks; one byte over the limit is refused `413` with a sentence that states the
            limit. ⚠️ The upload itself must finish within 60 seconds (the edge's read timeout): 256 MB needs ~35 Mbit/s
            upstream.
        activate (bool | Unset):  Default: True.
    """

    file: File
    activate: bool | Unset = True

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

        install_site_word_press_plugin_files_body = cls(
            file=file,
            activate=activate,
        )

        return install_site_word_press_plugin_files_body
