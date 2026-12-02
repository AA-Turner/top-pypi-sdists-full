from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tax_choice import TaxChoice
    from ..models.tax_rate import TaxRate


T = TypeVar("T", bound="TaxRateList")


@_attrs_define
class TaxRateList:
    """
    Attributes:
        data (list[TaxRate]):
        total (int):
        categories (list[TaxChoice]):
    """

    data: list[TaxRate]
    total: int
    categories: list[TaxChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        categories = []
        for categories_item_data in self.categories:
            categories_item = categories_item_data.to_dict()
            categories.append(categories_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "categories": categories,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_choice import TaxChoice  # noqa: PLC0415
        from ..models.tax_rate import TaxRate  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = TaxRate.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        categories = []
        _categories = d.pop("categories")
        for categories_item_data in _categories:
            categories_item = TaxChoice.from_dict(categories_item_data)

            categories.append(categories_item)

        tax_rate_list = cls(
            data=data,
            total=total,
            categories=categories,
        )

        tax_rate_list.additional_properties = d
        return tax_rate_list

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
