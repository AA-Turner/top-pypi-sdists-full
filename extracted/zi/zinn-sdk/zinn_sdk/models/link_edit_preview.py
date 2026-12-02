from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LinkEditPreview")


@_attrs_define
class LinkEditPreview:
    """The three numbers a confirmation must name before anything is written.

    Computed from our own index, never by asking two hundred boxes: the confirmation is in the request path, and a
    request that fans out to the estate is the synchronous bottleneck CLAUDE.md 2.16 forbids.

        Attributes:
            links (int):
            posts (int):
            sites (int):
    """

    links: int
    posts: int
    sites: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        links = self.links

        posts = self.posts

        sites = self.sites

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "links": links,
                "posts": posts,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        links = d.pop("links")

        posts = d.pop("posts")

        sites = d.pop("sites")

        link_edit_preview = cls(
            links=links,
            posts=posts,
            sites=sites,
        )

        link_edit_preview.additional_properties = d
        return link_edit_preview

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
