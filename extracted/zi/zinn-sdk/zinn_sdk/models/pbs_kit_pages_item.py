from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PbsKitPagesItem")


@_attrs_define
class PbsKitPagesItem:
    """
    Attributes:
        slug (str):
        title (str):
        content (str): Block markup.
        front (bool | Unset):
    """

    slug: str
    title: str
    content: str
    front: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        content = self.content

        front = self.front

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "title": title,
                "content": content,
            }
        )
        if front is not UNSET:
            field_dict["front"] = front

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        title = d.pop("title")

        content = d.pop("content")

        front = d.pop("front", UNSET)

        pbs_kit_pages_item = cls(
            slug=slug,
            title=title,
            content=content,
            front=front,
        )

        pbs_kit_pages_item.additional_properties = d
        return pbs_kit_pages_item

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
