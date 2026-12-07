from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MapSiteWordPressNetworkSiteDomainResponse202DataItem")


@_attrs_define
class MapSiteWordPressNetworkSiteDomainResponse202DataItem:
    """
    Attributes:
        blog_id (int):  Example: 2.
        url (str):  Example: https://shop.example.com/.
        registered (str):  Example: 2026-12-05 10:00:00.
        last_updated (str):  Example: 2026-12-05 10:00:00.
        public (bool):
        archived (bool):
        spam (bool):
        deleted (bool):
    """

    blog_id: int
    url: str
    registered: str
    last_updated: str
    public: bool
    archived: bool
    spam: bool
    deleted: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blog_id = self.blog_id

        url = self.url

        registered = self.registered

        last_updated = self.last_updated

        public = self.public

        archived = self.archived

        spam = self.spam

        deleted = self.deleted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "blog_id": blog_id,
                "url": url,
                "registered": registered,
                "last_updated": last_updated,
                "public": public,
                "archived": archived,
                "spam": spam,
                "deleted": deleted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blog_id = d.pop("blog_id")

        url = d.pop("url")

        registered = d.pop("registered")

        last_updated = d.pop("last_updated")

        public = d.pop("public")

        archived = d.pop("archived")

        spam = d.pop("spam")

        deleted = d.pop("deleted")

        map_site_word_press_network_site_domain_response_202_data_item = cls(
            blog_id=blog_id,
            url=url,
            registered=registered,
            last_updated=last_updated,
            public=public,
            archived=archived,
            spam=spam,
            deleted=deleted,
        )

        map_site_word_press_network_site_domain_response_202_data_item.additional_properties = d
        return map_site_word_press_network_site_domain_response_202_data_item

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
