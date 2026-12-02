from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicBilling")


@_attrs_define
class PublicBilling:
    """The buyer block. Only `country` is required, because tax is country- and currency-aware and an order with no
    jurisdiction has no determinable tax; the rest can be completed later in the dashboard.

        Attributes:
            country (str): ISO 3166-1 alpha-2.
            legal_name (str | Unset):
            company_name (str | Unset):
            address_line1 (str | Unset):
            address_line2 (str | Unset):
            city (str | Unset):
            region (str | Unset):
            postcode (str | Unset):
            vat_number (str | Unset): Optional. Stored on the new account's billing details. The order is priced on the
                answer `vat_pin` records, never on a fresh lookup, so it cannot differ from the quote the visitor saw. With no
                valid pin the number is saved, VAT is charged on this order, and the number is checked again within minutes for
                later invoices. A number whose country prefix names a country other than `country` is refused `422`
                (`vat_number_country_mismatch`). A UK number cannot be checked yet and VAT is charged.
            vat_pin (str | Unset): Optional. The `vat_check.pin` from `POST /v1/public/pricing/tax-quote` for this same
                `country` and `vat_number`. A pin that is missing, expired, tampered with or issued for another country or
                number is ignored (the order is priced with VAT); it never refuses the checkout.
    """

    country: str
    legal_name: str | Unset = UNSET
    company_name: str | Unset = UNSET
    address_line1: str | Unset = UNSET
    address_line2: str | Unset = UNSET
    city: str | Unset = UNSET
    region: str | Unset = UNSET
    postcode: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    vat_pin: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        legal_name = self.legal_name

        company_name = self.company_name

        address_line1 = self.address_line1

        address_line2 = self.address_line2

        city = self.city

        region = self.region

        postcode = self.postcode

        vat_number = self.vat_number

        vat_pin = self.vat_pin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
            }
        )
        if legal_name is not UNSET:
            field_dict["legal_name"] = legal_name
        if company_name is not UNSET:
            field_dict["company_name"] = company_name
        if address_line1 is not UNSET:
            field_dict["address_line1"] = address_line1
        if address_line2 is not UNSET:
            field_dict["address_line2"] = address_line2
        if city is not UNSET:
            field_dict["city"] = city
        if region is not UNSET:
            field_dict["region"] = region
        if postcode is not UNSET:
            field_dict["postcode"] = postcode
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if vat_pin is not UNSET:
            field_dict["vat_pin"] = vat_pin

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        legal_name = d.pop("legal_name", UNSET)

        company_name = d.pop("company_name", UNSET)

        address_line1 = d.pop("address_line1", UNSET)

        address_line2 = d.pop("address_line2", UNSET)

        city = d.pop("city", UNSET)

        region = d.pop("region", UNSET)

        postcode = d.pop("postcode", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        vat_pin = d.pop("vat_pin", UNSET)

        public_billing = cls(
            country=country,
            legal_name=legal_name,
            company_name=company_name,
            address_line1=address_line1,
            address_line2=address_line2,
            city=city,
            region=region,
            postcode=postcode,
            vat_number=vat_number,
            vat_pin=vat_pin,
        )

        public_billing.additional_properties = d
        return public_billing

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
