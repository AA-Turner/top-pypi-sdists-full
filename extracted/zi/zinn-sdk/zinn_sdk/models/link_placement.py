from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LinkPlacement")


@_attrs_define
class LinkPlacement:
    """One link, in one post, on one site.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_domain (str):
        post_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_post_id (int): WordPress's own post id — the join key back to the site.
        post_title (str):
        post_url (str):
        href (str):
        anchor_text (str): May be empty. An image link is a real link.
        html (str): ⭐ The **whole `<a>` tag**. Sent in full because the bulk editor edits it in full — `rel`, `target`
            and the theme's classes are part of the link, not decoration to be flattened on the next save.
        count (int):
    """

    id: UUID
    site_id: UUID
    site_domain: str
    post_id: UUID
    wp_post_id: int
    post_title: str
    post_url: str
    href: str
    anchor_text: str
    html: str
    count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        site_domain = self.site_domain

        post_id = str(self.post_id)

        wp_post_id = self.wp_post_id

        post_title = self.post_title

        post_url = self.post_url

        href = self.href

        anchor_text = self.anchor_text

        html = self.html

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "site_domain": site_domain,
                "post_id": post_id,
                "wp_post_id": wp_post_id,
                "post_title": post_title,
                "post_url": post_url,
                "href": href,
                "anchor_text": anchor_text,
                "html": html,
                "count": count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        post_id = UUID(d.pop("post_id"))

        wp_post_id = d.pop("wp_post_id")

        post_title = d.pop("post_title")

        post_url = d.pop("post_url")

        href = d.pop("href")

        anchor_text = d.pop("anchor_text")

        html = d.pop("html")

        count = d.pop("count")

        link_placement = cls(
            id=id,
            site_id=site_id,
            site_domain=site_domain,
            post_id=post_id,
            wp_post_id=wp_post_id,
            post_title=post_title,
            post_url=post_url,
            href=href,
            anchor_text=anchor_text,
            html=html,
            count=count,
        )

        link_placement.additional_properties = d
        return link_placement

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
