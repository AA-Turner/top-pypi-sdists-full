from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutStatementCustomer")


@_attrs_define
class MarketplacePayoutStatementCustomer:
    """Our issuing legal entity — the customer on a self-billed invoice.

    Attributes:
        name (str | Unset):
        address (str | Unset):
        vat_number (str | Unset):
        company_number (str | Unset):
    """

    name: str | Unset = UNSET
    address: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    company_number: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        address = self.address

        vat_number = self.vat_number

        company_number = self.company_number

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if address is not UNSET:
            field_dict["address"] = address
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if company_number is not UNSET:
            field_dict["company_number"] = company_number

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        address = d.pop("address", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        company_number = d.pop("company_number", UNSET)

        marketplace_payout_statement_customer = cls(
            name=name,
            address=address,
            vat_number=vat_number,
            company_number=company_number,
        )

        marketplace_payout_statement_customer.additional_properties = d
        return marketplace_payout_statement_customer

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
