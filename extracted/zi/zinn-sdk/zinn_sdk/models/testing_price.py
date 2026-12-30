from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TestingPrice")


@_attrs_define
class TestingPrice:
    """
    Attributes:
        currency (str):
        tester_minor (int): Price of one tester, in minor units.
        min_testers (int):
        max_testers (int):
    """

    currency: str
    tester_minor: int
    min_testers: int
    max_testers: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        tester_minor = self.tester_minor

        min_testers = self.min_testers

        max_testers = self.max_testers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "tester_minor": tester_minor,
                "min_testers": min_testers,
                "max_testers": max_testers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        tester_minor = d.pop("tester_minor")

        min_testers = d.pop("min_testers")

        max_testers = d.pop("max_testers")

        testing_price = cls(
            currency=currency,
            tester_minor=tester_minor,
            min_testers=min_testers,
            max_testers=max_testers,
        )

        testing_price.additional_properties = d
        return testing_price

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
