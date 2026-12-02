from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_price import ResellerPrice


T = TypeVar("T", bound="ResellerPriceMarkupResult")


@_attrs_define
class ResellerPriceMarkupResult:
    """
    Attributes:
        data (list[ResellerPrice]):
        skipped_plan_ids (list[UUID]): Plans asked for that have no list price in this currency and interval (left
            unpriced).
    """

    data: list[ResellerPrice]
    skipped_plan_ids: list[UUID]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        skipped_plan_ids = []
        for skipped_plan_ids_item_data in self.skipped_plan_ids:
            skipped_plan_ids_item = str(skipped_plan_ids_item_data)
            skipped_plan_ids.append(skipped_plan_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "skipped_plan_ids": skipped_plan_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_price import ResellerPrice  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ResellerPrice.from_dict(data_item_data)

            data.append(data_item)

        skipped_plan_ids = []
        _skipped_plan_ids = d.pop("skipped_plan_ids")
        for skipped_plan_ids_item_data in _skipped_plan_ids:
            skipped_plan_ids_item = UUID(skipped_plan_ids_item_data)

            skipped_plan_ids.append(skipped_plan_ids_item)

        reseller_price_markup_result = cls(
            data=data,
            skipped_plan_ids=skipped_plan_ids,
        )

        reseller_price_markup_result.additional_properties = d
        return reseller_price_markup_result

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
