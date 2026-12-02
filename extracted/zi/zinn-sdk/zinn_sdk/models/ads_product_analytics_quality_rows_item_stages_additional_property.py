from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsProductAnalyticsQualityRowsItemStagesAdditionalProperty")


@_attrs_define
class AdsProductAnalyticsQualityRowsItemStagesAdditionalProperty:
    """
    Attributes:
        people (int):
        upgraded (int):
        paid_rate (float):
        value_minor (int | None):
    """

    people: int
    upgraded: int
    paid_rate: float
    value_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        people = self.people

        upgraded = self.upgraded

        paid_rate = self.paid_rate

        value_minor: int | None
        value_minor = self.value_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "people": people,
                "upgraded": upgraded,
                "paid_rate": paid_rate,
                "value_minor": value_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        people = d.pop("people")

        upgraded = d.pop("upgraded")

        paid_rate = d.pop("paid_rate")

        def _parse_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value_minor = _parse_value_minor(d.pop("value_minor"))

        ads_product_analytics_quality_rows_item_stages_additional_property = cls(
            people=people,
            upgraded=upgraded,
            paid_rate=paid_rate,
            value_minor=value_minor,
        )

        ads_product_analytics_quality_rows_item_stages_additional_property.additional_properties = d
        return ads_product_analytics_quality_rows_item_stages_additional_property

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
