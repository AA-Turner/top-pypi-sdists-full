from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_domain_order_quote_settlement import PartnerDomainOrderQuoteSettlement

if TYPE_CHECKING:
    from ..models.partner_domain_order_quote_lines_item import PartnerDomainOrderQuoteLinesItem


T = TypeVar("T", bound="PartnerDomainOrderQuote")


@_attrs_define
class PartnerDomainOrderQuote:
    """
    Attributes:
        currency (str):
        subtotal_minor (int):
        discount_minor (int):
        tax_minor (int):
        total_minor (int):
        dry_run (bool):
        settlement (PartnerDomainOrderQuoteSettlement):
        lines (list[PartnerDomainOrderQuoteLinesItem]):
    """

    currency: str
    subtotal_minor: int
    discount_minor: int
    tax_minor: int
    total_minor: int
    dry_run: bool
    settlement: PartnerDomainOrderQuoteSettlement
    lines: list[PartnerDomainOrderQuoteLinesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        subtotal_minor = self.subtotal_minor

        discount_minor = self.discount_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        dry_run = self.dry_run

        settlement = self.settlement.value

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "discount_minor": discount_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "dry_run": dry_run,
                "settlement": settlement,
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_domain_order_quote_lines_item import PartnerDomainOrderQuoteLinesItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        discount_minor = d.pop("discount_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        dry_run = d.pop("dry_run")

        settlement = PartnerDomainOrderQuoteSettlement(d.pop("settlement"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = PartnerDomainOrderQuoteLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        partner_domain_order_quote = cls(
            currency=currency,
            subtotal_minor=subtotal_minor,
            discount_minor=discount_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            dry_run=dry_run,
            settlement=settlement,
            lines=lines,
        )

        partner_domain_order_quote.additional_properties = d
        return partner_domain_order_quote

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
