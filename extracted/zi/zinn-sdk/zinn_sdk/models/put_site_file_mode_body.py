from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.put_site_file_mode_body_mode import PutSiteFileModeBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="PutSiteFileModeBody")


@_attrs_define
class PutSiteFileModeBody:
    """
    Attributes:
        path (str):
        mode (PutSiteFileModeBodyMode):
        subdomain (str | Unset):
    """

    path: str
    mode: PutSiteFileModeBodyMode
    subdomain: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        mode = self.mode.value

        subdomain = self.subdomain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "mode": mode,
            }
        )
        if subdomain is not UNSET:
            field_dict["subdomain"] = subdomain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        mode = PutSiteFileModeBodyMode(d.pop("mode"))

        subdomain = d.pop("subdomain", UNSET)

        put_site_file_mode_body = cls(
            path=path,
            mode=mode,
            subdomain=subdomain,
        )

        return put_site_file_mode_body
