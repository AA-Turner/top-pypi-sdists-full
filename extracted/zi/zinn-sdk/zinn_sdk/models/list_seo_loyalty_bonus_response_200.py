from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_loyalty_bonus_row import SeoLoyaltyBonusRow
    from ..models.seo_loyalty_premium import SeoLoyaltyPremium


T = TypeVar("T", bound="ListSeoLoyaltyBonusResponse200")


@_attrs_define
class ListSeoLoyaltyBonusResponse200:
    """
    Attributes:
        items (list[SeoLoyaltyBonusRow]):
        premium (None | SeoLoyaltyPremium): The optional premium directories (paid listings, one-off, bought through
            `purchaseExtra`), offered for the org's oldest automation brand once it is past `eligible_at`; null before then
            or when no directory fits the brand.
    """

    items: list[SeoLoyaltyBonusRow]
    premium: None | SeoLoyaltyPremium
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_loyalty_premium import SeoLoyaltyPremium  # noqa: PLC0415

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        premium: dict[str, Any] | None
        if isinstance(self.premium, SeoLoyaltyPremium):
            premium = self.premium.to_dict()
        else:
            premium = self.premium

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "premium": premium,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_loyalty_bonus_row import SeoLoyaltyBonusRow  # noqa: PLC0415
        from ..models.seo_loyalty_premium import SeoLoyaltyPremium  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SeoLoyaltyBonusRow.from_dict(items_item_data)

            items.append(items_item)

        def _parse_premium(data: object) -> None | SeoLoyaltyPremium:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                premium_type_0 = SeoLoyaltyPremium.from_dict(data)

                return premium_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoLoyaltyPremium, data)

        premium = _parse_premium(d.pop("premium"))

        list_seo_loyalty_bonus_response_200 = cls(
            items=items,
            premium=premium,
        )

        list_seo_loyalty_bonus_response_200.additional_properties = d
        return list_seo_loyalty_bonus_response_200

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
