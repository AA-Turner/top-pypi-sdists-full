from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_stock_attribution import SocialStockAttribution


T = TypeVar("T", bound="SocialMediaAsset")


@_attrs_define
class SocialMediaAsset:
    """
    Attributes:
        id (UUID):
        content_type (str):
        size_bytes (int):
        alt_text (str):
        filename (str):
        url (str):
        width (int | None | Unset):
        height (int | None | Unset):
        attribution (None | SocialStockAttribution | Unset): Set on a stock import (author, licence, credit); null for
            an upload.
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    content_type: str
    size_bytes: int
    alt_text: str
    filename: str
    url: str
    width: int | None | Unset = UNSET
    height: int | None | Unset = UNSET
    attribution: None | SocialStockAttribution | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.social_stock_attribution import SocialStockAttribution  # noqa: PLC0415

        id = str(self.id)

        content_type = self.content_type

        size_bytes = self.size_bytes

        alt_text = self.alt_text

        filename = self.filename

        url = self.url

        width: int | None | Unset
        if isinstance(self.width, Unset):
            width = UNSET
        else:
            width = self.width

        height: int | None | Unset
        if isinstance(self.height, Unset):
            height = UNSET
        else:
            height = self.height

        attribution: dict[str, Any] | None | Unset
        if isinstance(self.attribution, Unset):
            attribution = UNSET
        elif isinstance(self.attribution, SocialStockAttribution):
            attribution = self.attribution.to_dict()
        else:
            attribution = self.attribution

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "content_type": content_type,
                "size_bytes": size_bytes,
                "alt_text": alt_text,
                "filename": filename,
                "url": url,
            }
        )
        if width is not UNSET:
            field_dict["width"] = width
        if height is not UNSET:
            field_dict["height"] = height
        if attribution is not UNSET:
            field_dict["attribution"] = attribution
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_stock_attribution import SocialStockAttribution  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        content_type = d.pop("content_type")

        size_bytes = d.pop("size_bytes")

        alt_text = d.pop("alt_text")

        filename = d.pop("filename")

        url = d.pop("url")

        def _parse_width(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        width = _parse_width(d.pop("width", UNSET))

        def _parse_height(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        height = _parse_height(d.pop("height", UNSET))

        def _parse_attribution(data: object) -> None | SocialStockAttribution | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                attribution_type_1 = SocialStockAttribution.from_dict(data)

                return attribution_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SocialStockAttribution | Unset, data)

        attribution = _parse_attribution(d.pop("attribution", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        social_media_asset = cls(
            id=id,
            content_type=content_type,
            size_bytes=size_bytes,
            alt_text=alt_text,
            filename=filename,
            url=url,
            width=width,
            height=height,
            attribution=attribution,
            created_at=created_at,
        )

        social_media_asset.additional_properties = d
        return social_media_asset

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
