from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MozVendorUsagePlansItem")


@_attrs_define
class MozVendorUsagePlansItem:
    """
    Attributes:
        key (str):
        name (str):
        monthly_minor (int):
        currency (str):
        rows_included (int):
        is_current (bool):
        overage_minor_per_block (int | None | Unset):
        overage_block_rows (int | Unset):
    """

    key: str
    name: str
    monthly_minor: int
    currency: str
    rows_included: int
    is_current: bool
    overage_minor_per_block: int | None | Unset = UNSET
    overage_block_rows: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        monthly_minor = self.monthly_minor

        currency = self.currency

        rows_included = self.rows_included

        is_current = self.is_current

        overage_minor_per_block: int | None | Unset
        if isinstance(self.overage_minor_per_block, Unset):
            overage_minor_per_block = UNSET
        else:
            overage_minor_per_block = self.overage_minor_per_block

        overage_block_rows = self.overage_block_rows

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "monthly_minor": monthly_minor,
                "currency": currency,
                "rows_included": rows_included,
                "is_current": is_current,
            }
        )
        if overage_minor_per_block is not UNSET:
            field_dict["overage_minor_per_block"] = overage_minor_per_block
        if overage_block_rows is not UNSET:
            field_dict["overage_block_rows"] = overage_block_rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        monthly_minor = d.pop("monthly_minor")

        currency = d.pop("currency")

        rows_included = d.pop("rows_included")

        is_current = d.pop("is_current")

        def _parse_overage_minor_per_block(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        overage_minor_per_block = _parse_overage_minor_per_block(d.pop("overage_minor_per_block", UNSET))

        overage_block_rows = d.pop("overage_block_rows", UNSET)

        moz_vendor_usage_plans_item = cls(
            key=key,
            name=name,
            monthly_minor=monthly_minor,
            currency=currency,
            rows_included=rows_included,
            is_current=is_current,
            overage_minor_per_block=overage_minor_per_block,
            overage_block_rows=overage_block_rows,
        )

        moz_vendor_usage_plans_item.additional_properties = d
        return moz_vendor_usage_plans_item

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
