from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteLinkReportRequestPostsItemLinksItem")


@_attrs_define
class SiteLinkReportRequestPostsItemLinksItem:
    """
    Attributes:
        href (str):
        html (str): ⭐ The **whole `<a>` tag**, opening tag through `</a>`. Required, and never synthesised engine-side:
            this exact string is what the bulk editor will rewrite on a live customer site, so a fabricated one is a future
            edit that silently drops the `rel` the customer had.
        text (str | Unset):
        count (int | Unset): Occurrences of that exact tag in that post. Default: 1.
    """

    href: str
    html: str
    text: str | Unset = UNSET
    count: int | Unset = 1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        href = self.href

        html = self.html

        text = self.text

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "href": href,
                "html": html,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if count is not UNSET:
            field_dict["count"] = count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        href = d.pop("href")

        html = d.pop("html")

        text = d.pop("text", UNSET)

        count = d.pop("count", UNSET)

        site_link_report_request_posts_item_links_item = cls(
            href=href,
            html=html,
            text=text,
            count=count,
        )

        site_link_report_request_posts_item_links_item.additional_properties = d
        return site_link_report_request_posts_item_links_item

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
