from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_portfolio_item_image_type_0 import MarketplacePortfolioItemImageType0


T = TypeVar("T", bound="MarketplacePortfolioItem")


@_attrs_define
class MarketplacePortfolioItem:
    """
    Attributes:
        id (UUID):
        title (str):
        description (str):
        link_url (str):
        image (MarketplacePortfolioItemImageType0 | None):
        width (int | Unset):
        height (int | Unset):
    """

    id: UUID
    title: str
    description: str
    link_url: str
    image: MarketplacePortfolioItemImageType0 | None
    width: int | Unset = UNSET
    height: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_portfolio_item_image_type_0 import MarketplacePortfolioItemImageType0  # noqa: PLC0415

        id = str(self.id)

        title = self.title

        description = self.description

        link_url = self.link_url

        image: dict[str, Any] | None
        if isinstance(self.image, MarketplacePortfolioItemImageType0):
            image = self.image.to_dict()
        else:
            image = self.image

        width = self.width

        height = self.height

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "description": description,
                "link_url": link_url,
                "image": image,
            }
        )
        if width is not UNSET:
            field_dict["width"] = width
        if height is not UNSET:
            field_dict["height"] = height

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_portfolio_item_image_type_0 import MarketplacePortfolioItemImageType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        description = d.pop("description")

        link_url = d.pop("link_url")

        def _parse_image(data: object) -> MarketplacePortfolioItemImageType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                image_type_0 = MarketplacePortfolioItemImageType0.from_dict(data)

                return image_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePortfolioItemImageType0 | None, data)

        image = _parse_image(d.pop("image"))

        width = d.pop("width", UNSET)

        height = d.pop("height", UNSET)

        marketplace_portfolio_item = cls(
            id=id,
            title=title,
            description=description,
            link_url=link_url,
            image=image,
            width=width,
            height=height,
        )

        marketplace_portfolio_item.additional_properties = d
        return marketplace_portfolio_item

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
