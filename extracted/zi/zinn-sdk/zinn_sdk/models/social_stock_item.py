from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_stock_attribution_licence import SocialStockAttributionLicence
from ..models.social_stock_attribution_source import SocialStockAttributionSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialStockItem")


@_attrs_define
class SocialStockItem:
    """
    Attributes:
        source (SocialStockAttributionSource):
        id (str):
        title (str):
        author (str):
        licence (SocialStockAttributionLicence):
        licence_name (str):
        source_url (str):
        credit (str): Ready to paste beside the post: author, licence, page.
        thumb_url (str):
        width (int | Unset):
        height (int | Unset):
        content_type (str | Unset):
        author_url (str | Unset):
        licence_url (str | Unset):
        attribution_required (bool | Unset):
    """

    source: SocialStockAttributionSource
    id: str
    title: str
    author: str
    licence: SocialStockAttributionLicence
    licence_name: str
    source_url: str
    credit: str
    thumb_url: str
    width: int | Unset = UNSET
    height: int | Unset = UNSET
    content_type: str | Unset = UNSET
    author_url: str | Unset = UNSET
    licence_url: str | Unset = UNSET
    attribution_required: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        id = self.id

        title = self.title

        author = self.author

        licence = self.licence.value

        licence_name = self.licence_name

        source_url = self.source_url

        credit = self.credit

        thumb_url = self.thumb_url

        width = self.width

        height = self.height

        content_type = self.content_type

        author_url = self.author_url

        licence_url = self.licence_url

        attribution_required = self.attribution_required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "id": id,
                "title": title,
                "author": author,
                "licence": licence,
                "licence_name": licence_name,
                "source_url": source_url,
                "credit": credit,
                "thumb_url": thumb_url,
            }
        )
        if width is not UNSET:
            field_dict["width"] = width
        if height is not UNSET:
            field_dict["height"] = height
        if content_type is not UNSET:
            field_dict["content_type"] = content_type
        if author_url is not UNSET:
            field_dict["author_url"] = author_url
        if licence_url is not UNSET:
            field_dict["licence_url"] = licence_url
        if attribution_required is not UNSET:
            field_dict["attribution_required"] = attribution_required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = SocialStockAttributionSource(d.pop("source"))

        id = d.pop("id")

        title = d.pop("title")

        author = d.pop("author")

        licence = SocialStockAttributionLicence(d.pop("licence"))

        licence_name = d.pop("licence_name")

        source_url = d.pop("source_url")

        credit = d.pop("credit")

        thumb_url = d.pop("thumb_url")

        width = d.pop("width", UNSET)

        height = d.pop("height", UNSET)

        content_type = d.pop("content_type", UNSET)

        author_url = d.pop("author_url", UNSET)

        licence_url = d.pop("licence_url", UNSET)

        attribution_required = d.pop("attribution_required", UNSET)

        social_stock_item = cls(
            source=source,
            id=id,
            title=title,
            author=author,
            licence=licence,
            licence_name=licence_name,
            source_url=source_url,
            credit=credit,
            thumb_url=thumb_url,
            width=width,
            height=height,
            content_type=content_type,
            author_url=author_url,
            licence_url=licence_url,
            attribution_required=attribution_required,
        )

        social_stock_item.additional_properties = d
        return social_stock_item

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
