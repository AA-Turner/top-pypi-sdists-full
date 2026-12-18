from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.list_site_mode_template_previews_response_200_templates_item_layout import (
    ListSiteModeTemplatePreviewsResponse200TemplatesItemLayout,
)

T = TypeVar("T", bound="ListSiteModeTemplatePreviewsResponse200TemplatesItem")


@_attrs_define
class ListSiteModeTemplatePreviewsResponse200TemplatesItem:
    """
    Attributes:
        key (str):
        group (str):
        name (str):
        layout (ListSiteModeTemplatePreviewsResponse200TemplatesItemLayout):
        accent (str):
        d_accent (str):
        html (str): The complete HTML document, for a sandboxed frame.
    """

    key: str
    group: str
    name: str
    layout: ListSiteModeTemplatePreviewsResponse200TemplatesItemLayout
    accent: str
    d_accent: str
    html: str

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        group = self.group

        name = self.name

        layout = self.layout.value

        accent = self.accent

        d_accent = self.d_accent

        html = self.html

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "group": group,
                "name": name,
                "layout": layout,
                "accent": accent,
                "d_accent": d_accent,
                "html": html,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        group = d.pop("group")

        name = d.pop("name")

        layout = ListSiteModeTemplatePreviewsResponse200TemplatesItemLayout(d.pop("layout"))

        accent = d.pop("accent")

        d_accent = d.pop("d_accent")

        html = d.pop("html")

        list_site_mode_template_previews_response_200_templates_item = cls(
            key=key,
            group=group,
            name=name,
            layout=layout,
            accent=accent,
            d_accent=d_accent,
            html=html,
        )

        return list_site_mode_template_previews_response_200_templates_item
