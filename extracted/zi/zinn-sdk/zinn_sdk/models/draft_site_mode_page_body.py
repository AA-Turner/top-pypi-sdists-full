from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.draft_site_mode_page_body_mode import DraftSiteModePageBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="DraftSiteModePageBody")


@_attrs_define
class DraftSiteModePageBody:
    """
    Attributes:
        mode (DraftSiteModePageBodyMode):
        locale (str | Unset):  Default: 'en'.
    """

    mode: DraftSiteModePageBodyMode
    locale: str | Unset = "en"

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        locale = self.locale

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "mode": mode,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = DraftSiteModePageBodyMode(d.pop("mode"))

        locale = d.pop("locale", UNSET)

        draft_site_mode_page_body = cls(
            mode=mode,
            locale=locale,
        )

        return draft_site_mode_page_body
