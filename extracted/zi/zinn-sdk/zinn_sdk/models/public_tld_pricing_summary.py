from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicTldPricingSummary")


@_attrs_define
class PublicTldPricingSummary:
    """Whole-collection facts, counted rather than derived from the page in hand. First page only.

    Attributes:
        currency (str): The currency every price in this response is expressed in (USD).
        active (int): How many extensions we sell. **This is the number a "search across N extensions" line must read.**
            A constant in a page template is a public claim that goes stale the first time the catalogue sync deactivates a
            registry.
        matched (int): How many match the current `q`/`category`. Equals `active` when unfiltered.
    """

    currency: str
    active: int
    matched: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        active = self.active

        matched = self.matched

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "active": active,
                "matched": matched,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        active = d.pop("active")

        matched = d.pop("matched")

        public_tld_pricing_summary = cls(
            currency=currency,
            active=active,
            matched=matched,
        )

        public_tld_pricing_summary.additional_properties = d
        return public_tld_pricing_summary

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
