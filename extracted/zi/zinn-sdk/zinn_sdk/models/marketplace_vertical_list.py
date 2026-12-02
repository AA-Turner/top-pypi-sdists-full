from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_choice import MarketplaceChoice
    from ..models.marketplace_vertical import MarketplaceVertical


T = TypeVar("T", bound="MarketplaceVerticalList")


@_attrs_define
class MarketplaceVerticalList:
    """
    Attributes:
        data (list[MarketplaceVertical]):
        total (int):
        max_category_depth (int): How deep a category tree may go, served so the console never re-implements the bound
            and disagrees with the engine about whether a move is legal.
        storefront_layouts (list[MarketplaceChoice] | Unset): Served for the same reason: a layout the engine gained and
            the console has no option for is a layout no operator can ever select.
    """

    data: list[MarketplaceVertical]
    total: int
    max_category_depth: int
    storefront_layouts: list[MarketplaceChoice] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        max_category_depth = self.max_category_depth

        storefront_layouts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.storefront_layouts, Unset):
            storefront_layouts = []
            for storefront_layouts_item_data in self.storefront_layouts:
                storefront_layouts_item = storefront_layouts_item_data.to_dict()
                storefront_layouts.append(storefront_layouts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "max_category_depth": max_category_depth,
            }
        )
        if storefront_layouts is not UNSET:
            field_dict["storefront_layouts"] = storefront_layouts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_choice import MarketplaceChoice  # noqa: PLC0415
        from ..models.marketplace_vertical import MarketplaceVertical  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplaceVertical.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        max_category_depth = d.pop("max_category_depth")

        _storefront_layouts = d.pop("storefront_layouts", UNSET)
        storefront_layouts: list[MarketplaceChoice] | Unset = UNSET
        if _storefront_layouts is not UNSET:
            storefront_layouts = []
            for storefront_layouts_item_data in _storefront_layouts:
                storefront_layouts_item = MarketplaceChoice.from_dict(storefront_layouts_item_data)

                storefront_layouts.append(storefront_layouts_item)

        marketplace_vertical_list = cls(
            data=data,
            total=total,
            max_category_depth=max_category_depth,
            storefront_layouts=storefront_layouts,
        )

        marketplace_vertical_list.additional_properties = d
        return marketplace_vertical_list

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
