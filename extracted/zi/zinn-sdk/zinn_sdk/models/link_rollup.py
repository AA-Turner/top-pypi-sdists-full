from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LinkRollup")


@_attrs_define
class LinkRollup:
    """Combined totals across **every** target the filters matched — the *"including variants of it"* number. Not the sum
    of the page, so it does not change as you page.

        Attributes:
            targets (int):
            links (int):
            posts (int):
            sites (int): ⚠️ **Distinct** sites across the match, not a sum of the rows' `site_count`. A sum double-counts
                the site linking to both `example.org` and `blog.example.org`, and "from how many of my sites" is the number
                used to judge footprint.
    """

    targets: int
    links: int
    posts: int
    sites: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        targets = self.targets

        links = self.links

        posts = self.posts

        sites = self.sites

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "targets": targets,
                "links": links,
                "posts": posts,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        targets = d.pop("targets")

        links = d.pop("links")

        posts = d.pop("posts")

        sites = d.pop("sites")

        link_rollup = cls(
            targets=targets,
            links=links,
            posts=posts,
            sites=sites,
        )

        link_rollup.additional_properties = d
        return link_rollup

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
