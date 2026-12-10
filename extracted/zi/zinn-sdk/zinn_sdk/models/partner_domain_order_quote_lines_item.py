from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerDomainOrderQuoteLinesItem")


@_attrs_define
class PartnerDomainOrderQuoteLinesItem:
    """
    Attributes:
        fqdn (str):
        kind (str):
        period_years (int):
        unit_amount_minor (int):
        discount_minor (int):
        tax_amount_minor (int):
        premium (bool):
        price_by_year_minor (list[int] | Unset): DOMPRICE (2026-12-09): the line's list price year by year (before
            discount), summing to the line's list price. Year 1 of a multi-year registration is the dearer of register and
            renew (the registrar charges a multi-year create at the renewal rate); years 2..N are the renewal price. Empty
            on a line that is not priced per year (a transfer, an add-on, a premium name).
    """

    fqdn: str
    kind: str
    period_years: int
    unit_amount_minor: int
    discount_minor: int
    tax_amount_minor: int
    premium: bool
    price_by_year_minor: list[int] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        kind = self.kind

        period_years = self.period_years

        unit_amount_minor = self.unit_amount_minor

        discount_minor = self.discount_minor

        tax_amount_minor = self.tax_amount_minor

        premium = self.premium

        price_by_year_minor: list[int] | Unset = UNSET
        if not isinstance(self.price_by_year_minor, Unset):
            price_by_year_minor = self.price_by_year_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "kind": kind,
                "period_years": period_years,
                "unit_amount_minor": unit_amount_minor,
                "discount_minor": discount_minor,
                "tax_amount_minor": tax_amount_minor,
                "premium": premium,
            }
        )
        if price_by_year_minor is not UNSET:
            field_dict["price_by_year_minor"] = price_by_year_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        kind = d.pop("kind")

        period_years = d.pop("period_years")

        unit_amount_minor = d.pop("unit_amount_minor")

        discount_minor = d.pop("discount_minor")

        tax_amount_minor = d.pop("tax_amount_minor")

        premium = d.pop("premium")

        price_by_year_minor = cast(list[int], d.pop("price_by_year_minor", UNSET))

        partner_domain_order_quote_lines_item = cls(
            fqdn=fqdn,
            kind=kind,
            period_years=period_years,
            unit_amount_minor=unit_amount_minor,
            discount_minor=discount_minor,
            tax_amount_minor=tax_amount_minor,
            premium=premium,
            price_by_year_minor=price_by_year_minor,
        )

        partner_domain_order_quote_lines_item.additional_properties = d
        return partner_domain_order_quote_lines_item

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
