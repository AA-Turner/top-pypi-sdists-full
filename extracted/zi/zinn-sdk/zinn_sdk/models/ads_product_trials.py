from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_product_trial import AdsProductTrial


T = TypeVar("T", bound="AdsProductTrials")


@_attrs_define
class AdsProductTrials:
    """
    Attributes:
        connection_id (UUID):
        business_type (str): The account's business type ("" = not chosen); the recommendation follows it.
        choices (list[int]): The lengths that may be chosen, in days.
        recommended_days (int): Our recommended trial length for this account.
        longest_days (int): The longest trial the account's products run — how long a campaign's sales verdict waits.
        products (list[AdsProductTrial]):
    """

    connection_id: UUID
    business_type: str
    choices: list[int]
    recommended_days: int
    longest_days: int
    products: list[AdsProductTrial]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        business_type = self.business_type

        choices = self.choices

        recommended_days = self.recommended_days

        longest_days = self.longest_days

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "business_type": business_type,
                "choices": choices,
                "recommended_days": recommended_days,
                "longest_days": longest_days,
                "products": products,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_product_trial import AdsProductTrial  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        business_type = d.pop("business_type")

        choices = cast(list[int], d.pop("choices"))

        recommended_days = d.pop("recommended_days")

        longest_days = d.pop("longest_days")

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = AdsProductTrial.from_dict(products_item_data)

            products.append(products_item)

        ads_product_trials = cls(
            connection_id=connection_id,
            business_type=business_type,
            choices=choices,
            recommended_days=recommended_days,
            longest_days=longest_days,
            products=products,
        )

        ads_product_trials.additional_properties = d
        return ads_product_trials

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
