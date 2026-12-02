from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsMetaPage")


@_attrs_define
class AdsMetaPage:
    """
    Attributes:
        page_id (str):
        name (str):
        link (str): The Page's https link, or empty.
        picture_url (str):
        followers (int):
        fans (int):
    """

    page_id: str
    name: str
    link: str
    picture_url: str
    followers: int
    fans: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        page_id = self.page_id

        name = self.name

        link = self.link

        picture_url = self.picture_url

        followers = self.followers

        fans = self.fans

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "page_id": page_id,
                "name": name,
                "link": link,
                "picture_url": picture_url,
                "followers": followers,
                "fans": fans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        page_id = d.pop("page_id")

        name = d.pop("name")

        link = d.pop("link")

        picture_url = d.pop("picture_url")

        followers = d.pop("followers")

        fans = d.pop("fans")

        ads_meta_page = cls(
            page_id=page_id,
            name=name,
            link=link,
            picture_url=picture_url,
            followers=followers,
            fans=fans,
        )

        ads_meta_page.additional_properties = d
        return ads_meta_page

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
