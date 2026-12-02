from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="XeroSyncLine")


@_attrs_define
class XeroSyncLine:
    """
    Attributes:
        description (str):
        country (str): The customer's country for this line — ISO 3166-1 alpha-2 of the billing address (then the VAT
            place of supply), or `Unknown`. Posted to Xero as the `Country` tracking option on the line, so the company's
            per-country sales can be read from Xero (docs/311 §13). The summary is split into one line per (tax rate,
            country); the document total is unchanged.
        tax_rate_name (str): The Xero tax rate by NAME. Resolved to its `TaxType` code against the live Xero at post
            time, and the run **refuses** if the rate is missing, archived, or not the percentage this platform expects — a
            wrong rate misstates a filed return.
        net_minor (int): Net turnover in minor units. ⛔ Never a float (CLAUDE.md §2.8).
        currency (str):
        document_count (int): How many customer invoices (or, on a credit-note document, credit notes) this one summary
            line represents — documents, never invoice lines. The line's `description` starts with the same number: `N sales
            — …` or `N refunds — …` (docs/311 §15).
    """

    description: str
    country: str
    tax_rate_name: str
    net_minor: int
    currency: str
    document_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        country = self.country

        tax_rate_name = self.tax_rate_name

        net_minor = self.net_minor

        currency = self.currency

        document_count = self.document_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "description": description,
                "country": country,
                "tax_rate_name": tax_rate_name,
                "net_minor": net_minor,
                "currency": currency,
                "document_count": document_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        country = d.pop("country")

        tax_rate_name = d.pop("tax_rate_name")

        net_minor = d.pop("net_minor")

        currency = d.pop("currency")

        document_count = d.pop("document_count")

        xero_sync_line = cls(
            description=description,
            country=country,
            tax_rate_name=tax_rate_name,
            net_minor=net_minor,
            currency=currency,
            document_count=document_count,
        )

        xero_sync_line.additional_properties = d
        return xero_sync_line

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
