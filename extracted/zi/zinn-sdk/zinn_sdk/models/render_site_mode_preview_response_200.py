from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="RenderSiteModePreviewResponse200")


@_attrs_define
class RenderSiteModePreviewResponse200:
    """
    Attributes:
        html (str):
    """

    html: str

    def to_dict(self) -> dict[str, Any]:
        html = self.html

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "html": html,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        html = d.pop("html")

        render_site_mode_preview_response_200 = cls(
            html=html,
        )

        return render_site_mode_preview_response_200
