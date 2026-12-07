from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.list_site_mode_templates_response_200_templates_item_layout import (
    ListSiteModeTemplatesResponse200TemplatesItemLayout,
)

T = TypeVar("T", bound="ListSiteModeTemplatesResponse200TemplatesItem")


@_attrs_define
class ListSiteModeTemplatesResponse200TemplatesItem:
    """
    Attributes:
        key (str):
        group (str): `general`, or the key of a niche in `niches`.
        name (str):
        layout (ListSiteModeTemplatesResponse200TemplatesItemLayout):
        accent (str): Light accent colour (hex).
        d_accent (str): Dark accent colour (hex).
    """

    key: str
    group: str
    name: str
    layout: ListSiteModeTemplatesResponse200TemplatesItemLayout
    accent: str
    d_accent: str

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        group = self.group

        name = self.name

        layout = self.layout.value

        accent = self.accent

        d_accent = self.d_accent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "group": group,
                "name": name,
                "layout": layout,
                "accent": accent,
                "d_accent": d_accent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        group = d.pop("group")

        name = d.pop("name")

        layout = ListSiteModeTemplatesResponse200TemplatesItemLayout(d.pop("layout"))

        accent = d.pop("accent")

        d_accent = d.pop("d_accent")

        list_site_mode_templates_response_200_templates_item = cls(
            key=key,
            group=group,
            name=name,
            layout=layout,
            accent=accent,
            d_accent=d_accent,
        )

        return list_site_mode_templates_response_200_templates_item
