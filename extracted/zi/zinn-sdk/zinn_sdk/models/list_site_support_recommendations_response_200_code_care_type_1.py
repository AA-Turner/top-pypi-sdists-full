from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListSiteSupportRecommendationsResponse200CodeCareType1")


@_attrs_define
class ListSiteSupportRecommendationsResponse200CodeCareType1:
    """
    Attributes:
        held (bool): The org already holds a Code Care plan; its hours cover the request first.
        hourly_minor (int): Pay-as-you-go hourly rate, integer minor units.
        currency (str): ISO 4217 code.
    """

    held: bool
    hourly_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        hourly_minor = self.hourly_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held": held,
                "hourly_minor": hourly_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held = d.pop("held")

        hourly_minor = d.pop("hourly_minor")

        currency = d.pop("currency")

        list_site_support_recommendations_response_200_code_care_type_1 = cls(
            held=held,
            hourly_minor=hourly_minor,
            currency=currency,
        )

        list_site_support_recommendations_response_200_code_care_type_1.additional_properties = d
        return list_site_support_recommendations_response_200_code_care_type_1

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
