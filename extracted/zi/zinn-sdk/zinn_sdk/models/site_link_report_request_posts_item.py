from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_link_report_request_posts_item_links_item import SiteLinkReportRequestPostsItemLinksItem


T = TypeVar("T", bound="SiteLinkReportRequestPostsItem")


@_attrs_define
class SiteLinkReportRequestPostsItem:
    """
    Attributes:
        wp_post_id (int):
        title (str | Unset):
        url (str | Unset): The permalink. Blank when the scanner could not resolve one — never faked.
        links (list[SiteLinkReportRequestPostsItemLinksItem] | Unset):
    """

    wp_post_id: int
    title: str | Unset = UNSET
    url: str | Unset = UNSET
    links: list[SiteLinkReportRequestPostsItemLinksItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wp_post_id = self.wp_post_id

        title = self.title

        url = self.url

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "wp_post_id": wp_post_id,
            }
        )
        if title is not UNSET:
            field_dict["title"] = title
        if url is not UNSET:
            field_dict["url"] = url
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_link_report_request_posts_item_links_item import SiteLinkReportRequestPostsItemLinksItem  # noqa: PLC0415

        d = dict(src_dict)
        wp_post_id = d.pop("wp_post_id")

        title = d.pop("title", UNSET)

        url = d.pop("url", UNSET)

        _links = d.pop("links", UNSET)
        links: list[SiteLinkReportRequestPostsItemLinksItem] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SiteLinkReportRequestPostsItemLinksItem.from_dict(links_item_data)

                links.append(links_item)

        site_link_report_request_posts_item = cls(
            wp_post_id=wp_post_id,
            title=title,
            url=url,
            links=links,
        )

        site_link_report_request_posts_item.additional_properties = d
        return site_link_report_request_posts_item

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
