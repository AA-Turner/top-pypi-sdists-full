from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_ai_image_model_price import AdminAiImageModelPrice
    from ..models.admin_ai_model_price import AdminAiModelPrice


T = TypeVar("T", bound="AdminAiModelPrices")


@_attrs_define
class AdminAiModelPrices:
    """
    Attributes:
        freshness_days (int): How many days a figure may go unverified before it reads as stale.
        prices (list[AdminAiModelPrice]):
        unpriced (list[str]): Verified models no ranked source can price. **These are not offerable** — every customer-
            facing picker withholds them — so this list is the operator's working list rather than an informational aside.
        stale (int): How many priced models are past the freshness window.
        image_prices (list[AdminAiImageModelPrice] | Unset): The image half of the same screen. Priced per image, in its
            own array, because the unit is not the same one.
        image_unpriced (list[str] | Unset): `provider/model_id` for every working image model with no price. Like its
            text counterpart these cannot be selected by anyone, and this is the only place they appear.
    """

    freshness_days: int
    prices: list[AdminAiModelPrice]
    unpriced: list[str]
    stale: int
    image_prices: list[AdminAiImageModelPrice] | Unset = UNSET
    image_unpriced: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        freshness_days = self.freshness_days

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        unpriced = self.unpriced

        stale = self.stale

        image_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.image_prices, Unset):
            image_prices = []
            for image_prices_item_data in self.image_prices:
                image_prices_item = image_prices_item_data.to_dict()
                image_prices.append(image_prices_item)

        image_unpriced: list[str] | Unset = UNSET
        if not isinstance(self.image_unpriced, Unset):
            image_unpriced = self.image_unpriced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "freshness_days": freshness_days,
                "prices": prices,
                "unpriced": unpriced,
                "stale": stale,
            }
        )
        if image_prices is not UNSET:
            field_dict["image_prices"] = image_prices
        if image_unpriced is not UNSET:
            field_dict["image_unpriced"] = image_unpriced

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ai_image_model_price import AdminAiImageModelPrice  # noqa: PLC0415
        from ..models.admin_ai_model_price import AdminAiModelPrice  # noqa: PLC0415

        d = dict(src_dict)
        freshness_days = d.pop("freshness_days")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = AdminAiModelPrice.from_dict(prices_item_data)

            prices.append(prices_item)

        unpriced = cast(list[str], d.pop("unpriced"))

        stale = d.pop("stale")

        _image_prices = d.pop("image_prices", UNSET)
        image_prices: list[AdminAiImageModelPrice] | Unset = UNSET
        if _image_prices is not UNSET:
            image_prices = []
            for image_prices_item_data in _image_prices:
                image_prices_item = AdminAiImageModelPrice.from_dict(image_prices_item_data)

                image_prices.append(image_prices_item)

        image_unpriced = cast(list[str], d.pop("image_unpriced", UNSET))

        admin_ai_model_prices = cls(
            freshness_days=freshness_days,
            prices=prices,
            unpriced=unpriced,
            stale=stale,
            image_prices=image_prices,
            image_unpriced=image_unpriced,
        )

        admin_ai_model_prices.additional_properties = d
        return admin_ai_model_prices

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
