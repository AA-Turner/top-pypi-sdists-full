from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_listing_multiple_type_0_basis import MarketplaceListingMultipleType0Basis
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceListingMultipleType0")


@_attrs_define
class MarketplaceListingMultipleType0:
    """s1014 L69 (docs/1068 Q17) — the business multiple: the asking price divided by the annual profit (12 x the listing's
    monthly profit), in hundredths (`250` = 2.50x). An ESTIMATE and NOT ADVICE (`estimate` and `not_advice` are always
    true). `basis` says where the profit came from: `verified` (a reading Zinn® took itself), `supplied` (a file the
    seller uploaded) or `declared` (typed by the seller, unverified). Null when the listing has no positive profit or no
    price, and while the valuation switch is OFF (except a pilot organisation's listings).

        Attributes:
            estimate (bool):
            not_advice (bool):
            multiple_x100 (int):
            ttm_profit_minor (int):
            price_minor (int):
            currency (str):
            basis (MarketplaceListingMultipleType0Basis):
            measured_by (str | Unset):
            measured_at (str | Unset):
    """

    estimate: bool
    not_advice: bool
    multiple_x100: int
    ttm_profit_minor: int
    price_minor: int
    currency: str
    basis: MarketplaceListingMultipleType0Basis
    measured_by: str | Unset = UNSET
    measured_at: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        estimate = self.estimate

        not_advice = self.not_advice

        multiple_x100 = self.multiple_x100

        ttm_profit_minor = self.ttm_profit_minor

        price_minor = self.price_minor

        currency = self.currency

        basis = self.basis.value

        measured_by = self.measured_by

        measured_at = self.measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "estimate": estimate,
                "not_advice": not_advice,
                "multiple_x100": multiple_x100,
                "ttm_profit_minor": ttm_profit_minor,
                "price_minor": price_minor,
                "currency": currency,
                "basis": basis,
            }
        )
        if measured_by is not UNSET:
            field_dict["measured_by"] = measured_by
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        estimate = d.pop("estimate")

        not_advice = d.pop("not_advice")

        multiple_x100 = d.pop("multiple_x100")

        ttm_profit_minor = d.pop("ttm_profit_minor")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        basis = MarketplaceListingMultipleType0Basis(d.pop("basis"))

        measured_by = d.pop("measured_by", UNSET)

        measured_at = d.pop("measured_at", UNSET)

        marketplace_listing_multiple_type_0 = cls(
            estimate=estimate,
            not_advice=not_advice,
            multiple_x100=multiple_x100,
            ttm_profit_minor=ttm_profit_minor,
            price_minor=price_minor,
            currency=currency,
            basis=basis,
            measured_by=measured_by,
            measured_at=measured_at,
        )

        marketplace_listing_multiple_type_0.additional_properties = d
        return marketplace_listing_multiple_type_0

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
