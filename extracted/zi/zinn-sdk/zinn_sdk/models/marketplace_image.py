from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceImage")


@_attrs_define
class MarketplaceImage:
    """
    Attributes:
        id (UUID):
        width (int): Pixel width AFTER orientation is applied. Required in the markup to reserve space — an `<img>`
            without it is the largest single source of layout shift.
        height (int): Pixel height after orientation is applied.
        is_cover (bool):
        position (int):
        url (None | str | Unset): The original. ⛔ `null` when no public delivery origin is configured, rather than a
            guessed URL — an R2 bucket is not public by default, and a card with a broken image is worse than a card with
            none.
        srcset (str | Unset): Width candidates through Cloudflare image resizing with `format=auto`, so a phone
            downloads a phone-sized AVIF/WebP and an old browser still gets something it can decode. Empty when no delivery
            origin is configured.
        alt (str | Unset):
    """

    id: UUID
    width: int
    height: int
    is_cover: bool
    position: int
    url: None | str | Unset = UNSET
    srcset: str | Unset = UNSET
    alt: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        width = self.width

        height = self.height

        is_cover = self.is_cover

        position = self.position

        url: None | str | Unset
        if isinstance(self.url, Unset):
            url = UNSET
        else:
            url = self.url

        srcset = self.srcset

        alt = self.alt

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "width": width,
                "height": height,
                "is_cover": is_cover,
                "position": position,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if srcset is not UNSET:
            field_dict["srcset"] = srcset
        if alt is not UNSET:
            field_dict["alt"] = alt

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        width = d.pop("width")

        height = d.pop("height")

        is_cover = d.pop("is_cover")

        position = d.pop("position")

        def _parse_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        url = _parse_url(d.pop("url", UNSET))

        srcset = d.pop("srcset", UNSET)

        alt = d.pop("alt", UNSET)

        marketplace_image = cls(
            id=id,
            width=width,
            height=height,
            is_cover=is_cover,
            position=position,
            url=url,
            srcset=srcset,
            alt=alt,
        )

        marketplace_image.additional_properties = d
        return marketplace_image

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
