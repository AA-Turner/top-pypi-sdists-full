from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.start_site_word_press_upload_body_kind import StartSiteWordPressUploadBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="StartSiteWordPressUploadBody")


@_attrs_define
class StartSiteWordPressUploadBody:
    """
    Attributes:
        kind (StartSiteWordPressUploadBodyKind):
        size (int): The file's exact size in bytes.
        file_name (str | Unset): Shown back to the customer only. Never used as a path anywhere.
        activate (bool | None | Unset): Activate after installing. Omitted: a plugin is activated and a theme is not,
            the same defaults as the single-request install.
    """

    kind: StartSiteWordPressUploadBodyKind
    size: int
    file_name: str | Unset = UNSET
    activate: bool | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        size = self.size

        file_name = self.file_name

        activate: bool | None | Unset
        if isinstance(self.activate, Unset):
            activate = UNSET
        else:
            activate = self.activate

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "size": size,
            }
        )
        if file_name is not UNSET:
            field_dict["file_name"] = file_name
        if activate is not UNSET:
            field_dict["activate"] = activate

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = StartSiteWordPressUploadBodyKind(d.pop("kind"))

        size = d.pop("size")

        file_name = d.pop("file_name", UNSET)

        def _parse_activate(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        activate = _parse_activate(d.pop("activate", UNSET))

        start_site_word_press_upload_body = cls(
            kind=kind,
            size=size,
            file_name=file_name,
            activate=activate,
        )

        return start_site_word_press_upload_body
