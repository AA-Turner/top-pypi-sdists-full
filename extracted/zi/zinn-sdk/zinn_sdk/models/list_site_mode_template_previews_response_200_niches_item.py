from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ListSiteModeTemplatePreviewsResponse200NichesItem")


@_attrs_define
class ListSiteModeTemplatePreviewsResponse200NichesItem:
    """
    Attributes:
        key (str):
        name (str):
    """

    key: str
    name: str

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        list_site_mode_template_previews_response_200_niches_item = cls(
            key=key,
            name=name,
        )

        return list_site_mode_template_previews_response_200_niches_item
