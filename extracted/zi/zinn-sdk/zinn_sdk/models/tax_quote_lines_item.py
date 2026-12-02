from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxQuoteLinesItem")


@_attrs_define
class TaxQuoteLinesItem:
    """
    Attributes:
        ref (str):
        net_minor (int):
        tax_minor (int):
        gross_minor (int):
        currency (str):
        rate_bps (int):
        treatment (str): The `docs/34` §2.2 treatment this line was rated under, or `""` where it could not be rated for
            display.
        place_of_supply (str | Unset): The country whose rate was applied. **Per line**, because one basket can
            legitimately produce two countries and two returns.
    """

    ref: str
    net_minor: int
    tax_minor: int
    gross_minor: int
    currency: str
    rate_bps: int
    treatment: str
    place_of_supply: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        net_minor = self.net_minor

        tax_minor = self.tax_minor

        gross_minor = self.gross_minor

        currency = self.currency

        rate_bps = self.rate_bps

        treatment = self.treatment

        place_of_supply = self.place_of_supply

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
                "net_minor": net_minor,
                "tax_minor": tax_minor,
                "gross_minor": gross_minor,
                "currency": currency,
                "rate_bps": rate_bps,
                "treatment": treatment,
            }
        )
        if place_of_supply is not UNSET:
            field_dict["place_of_supply"] = place_of_supply

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        net_minor = d.pop("net_minor")

        tax_minor = d.pop("tax_minor")

        gross_minor = d.pop("gross_minor")

        currency = d.pop("currency")

        rate_bps = d.pop("rate_bps")

        treatment = d.pop("treatment")

        place_of_supply = d.pop("place_of_supply", UNSET)

        tax_quote_lines_item = cls(
            ref=ref,
            net_minor=net_minor,
            tax_minor=tax_minor,
            gross_minor=gross_minor,
            currency=currency,
            rate_bps=rate_bps,
            treatment=treatment,
            place_of_supply=place_of_supply,
        )

        tax_quote_lines_item.additional_properties = d
        return tax_quote_lines_item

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
