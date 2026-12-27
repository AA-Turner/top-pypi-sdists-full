from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_addon_price_type_0 import AdsAddonPriceType0


T = TypeVar("T", bound="AdsPlanAddons")


@_attrs_define
class AdsPlanAddons:
    """
    Attributes:
        extra_account_blocks (int):
        extra_spend_blocks (int):
        extra_accounts_price (AdsAddonPriceType0 | None | Unset): A monthly add-on priced as this organisation's basket
            charges it, before tax; null when the add-on is not on sale.
        extra_spend_price (AdsAddonPriceType0 | None | Unset): A monthly add-on priced as this organisation's basket
            charges it, before tax; null when the add-on is not on sale.
    """

    extra_account_blocks: int
    extra_spend_blocks: int
    extra_accounts_price: AdsAddonPriceType0 | None | Unset = UNSET
    extra_spend_price: AdsAddonPriceType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_addon_price_type_0 import AdsAddonPriceType0  # noqa: PLC0415

        extra_account_blocks = self.extra_account_blocks

        extra_spend_blocks = self.extra_spend_blocks

        extra_accounts_price: dict[str, Any] | None | Unset
        if isinstance(self.extra_accounts_price, Unset):
            extra_accounts_price = UNSET
        elif isinstance(self.extra_accounts_price, AdsAddonPriceType0):
            extra_accounts_price = self.extra_accounts_price.to_dict()
        else:
            extra_accounts_price = self.extra_accounts_price

        extra_spend_price: dict[str, Any] | None | Unset
        if isinstance(self.extra_spend_price, Unset):
            extra_spend_price = UNSET
        elif isinstance(self.extra_spend_price, AdsAddonPriceType0):
            extra_spend_price = self.extra_spend_price.to_dict()
        else:
            extra_spend_price = self.extra_spend_price

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "extra_account_blocks": extra_account_blocks,
                "extra_spend_blocks": extra_spend_blocks,
            }
        )
        if extra_accounts_price is not UNSET:
            field_dict["extra_accounts_price"] = extra_accounts_price
        if extra_spend_price is not UNSET:
            field_dict["extra_spend_price"] = extra_spend_price

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_addon_price_type_0 import AdsAddonPriceType0  # noqa: PLC0415

        d = dict(src_dict)
        extra_account_blocks = d.pop("extra_account_blocks")

        extra_spend_blocks = d.pop("extra_spend_blocks")

        def _parse_extra_accounts_price(data: object) -> AdsAddonPriceType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_ads_addon_price_type_0 = AdsAddonPriceType0.from_dict(data)

                return componentsschemas_ads_addon_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAddonPriceType0 | None | Unset, data)

        extra_accounts_price = _parse_extra_accounts_price(d.pop("extra_accounts_price", UNSET))

        def _parse_extra_spend_price(data: object) -> AdsAddonPriceType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_ads_addon_price_type_0 = AdsAddonPriceType0.from_dict(data)

                return componentsschemas_ads_addon_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAddonPriceType0 | None | Unset, data)

        extra_spend_price = _parse_extra_spend_price(d.pop("extra_spend_price", UNSET))

        ads_plan_addons = cls(
            extra_account_blocks=extra_account_blocks,
            extra_spend_blocks=extra_spend_blocks,
            extra_accounts_price=extra_accounts_price,
            extra_spend_price=extra_spend_price,
        )

        ads_plan_addons.additional_properties = d
        return ads_plan_addons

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
