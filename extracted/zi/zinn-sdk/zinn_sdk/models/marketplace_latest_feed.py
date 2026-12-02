from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_latest_card import MarketplaceLatestCard


T = TypeVar("T", bound="MarketplaceLatestFeed")


@_attrs_define
class MarketplaceLatestFeed:
    """
    Attributes:
        data (list[MarketplaceLatestCard]):
        total (int): Live listings across the served verticals, not only the returned page.
        locale (str):
        verticals (list[str]): The vertical keys actually served, after unknown and archived ones were dropped.
        categories (list[str] | Unset): The `category` allow-list clauses applied (`<vertical>:<path>`, sorted), so a
            reader can tell a filtered feed from an engine that ignored the parameter (s1006). Empty when none were asked
            for.
    """

    data: list[MarketplaceLatestCard]
    total: int
    locale: str
    verticals: list[str]
    categories: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        locale = self.locale

        verticals = self.verticals

        categories: list[str] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = self.categories

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "locale": locale,
                "verticals": verticals,
            }
        )
        if categories is not UNSET:
            field_dict["categories"] = categories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_latest_card import MarketplaceLatestCard  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplaceLatestCard.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        locale = d.pop("locale")

        verticals = cast(list[str], d.pop("verticals"))

        categories = cast(list[str], d.pop("categories", UNSET))

        marketplace_latest_feed = cls(
            data=data,
            total=total,
            locale=locale,
            verticals=verticals,
            categories=categories,
        )

        marketplace_latest_feed.additional_properties = d
        return marketplace_latest_feed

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
