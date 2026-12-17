from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ZinnHubDirectPublishPageItemsItemGreyPriceType0")


@_attrs_define
class ZinnHubDirectPublishPageItemsItemGreyPriceType0:
    """The buyer price for a grey-niche order (vendor grey cost +25%, USD like `price`); null = no grey surcharge, a grey
    order pays `price`.

        Attributes:
            amount_minor (int | None | Unset):
            currency (str | Unset):
    """

    amount_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor: int | None | Unset
        if isinstance(self.amount_minor, Unset):
            amount_minor = UNSET
        else:
            amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor", UNSET))

        currency = d.pop("currency", UNSET)

        zinn_hub_direct_publish_page_items_item_grey_price_type_0 = cls(
            amount_minor=amount_minor,
            currency=currency,
        )

        zinn_hub_direct_publish_page_items_item_grey_price_type_0.additional_properties = d
        return zinn_hub_direct_publish_page_items_item_grey_price_type_0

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
