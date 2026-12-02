from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAiImageModelPriceUpdate")


@_attrs_define
class AdminAiImageModelPriceUpdate:
    """
    Attributes:
        price_usd_micros (int): USD micros per image. Must be at least 1 — a zero is refused by the column's own check
            constraint, because a zero price gave every image away free for a week.
    """

    price_usd_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        price_usd_micros = self.price_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "price_usd_micros": price_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        price_usd_micros = d.pop("price_usd_micros")

        admin_ai_image_model_price_update = cls(
            price_usd_micros=price_usd_micros,
        )

        admin_ai_image_model_price_update.additional_properties = d
        return admin_ai_image_model_price_update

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
