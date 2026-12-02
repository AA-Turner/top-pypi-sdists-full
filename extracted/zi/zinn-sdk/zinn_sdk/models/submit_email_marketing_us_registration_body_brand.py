from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.submit_email_marketing_us_registration_body_brand_entity_type import (
    SubmitEmailMarketingUsRegistrationBodyBrandEntityType,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="SubmitEmailMarketingUsRegistrationBodyBrand")


@_attrs_define
class SubmitEmailMarketingUsRegistrationBodyBrand:
    """
    Attributes:
        entity_type (SubmitEmailMarketingUsRegistrationBodyBrandEntityType):
        display_name (str):
        company_name (str): The legal name exactly as on the IRS record of the EIN (US), or as on the country's company
            register (any other country).
        ein (str): US - the 9-digit EIN (`12-3456789` or `123456789`). Elsewhere - the company registration or tax
            number. Never blank.
        vertical (str):
        email (str):
        phone (str): E.164. A US brand needs a US number (`+1` then 10 digits).
        street (str):
        city (str):
        state (str): US - the 2-letter state. Elsewhere - the region or county.
        postal_code (str): US - a ZIP code. Elsewhere - the postcode.
        website (str):
        country (str | Unset): ISO 3166-1 alpha-2 country where the business is registered (a code outside the ISO list,
            such as `ZZ`, is a 400 on `country`). A business outside the US registers too. For `US` the EIN, phone, state
            and ZIP keep their US shapes (400 per field otherwise); elsewhere `ein` is the company registration or tax
            number, `phone` any E.164 number, and `state` and `postal_code` free text. Default: 'US'.
        stock_symbol (str | Unset):
        stock_exchange (str | Unset):
    """

    entity_type: SubmitEmailMarketingUsRegistrationBodyBrandEntityType
    display_name: str
    company_name: str
    ein: str
    vertical: str
    email: str
    phone: str
    street: str
    city: str
    state: str
    postal_code: str
    website: str
    country: str | Unset = "US"
    stock_symbol: str | Unset = UNSET
    stock_exchange: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        entity_type = self.entity_type.value

        display_name = self.display_name

        company_name = self.company_name

        ein = self.ein

        vertical = self.vertical

        email = self.email

        phone = self.phone

        street = self.street

        city = self.city

        state = self.state

        postal_code = self.postal_code

        website = self.website

        country = self.country

        stock_symbol = self.stock_symbol

        stock_exchange = self.stock_exchange

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "entity_type": entity_type,
                "display_name": display_name,
                "company_name": company_name,
                "ein": ein,
                "vertical": vertical,
                "email": email,
                "phone": phone,
                "street": street,
                "city": city,
                "state": state,
                "postal_code": postal_code,
                "website": website,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if stock_symbol is not UNSET:
            field_dict["stock_symbol"] = stock_symbol
        if stock_exchange is not UNSET:
            field_dict["stock_exchange"] = stock_exchange

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        entity_type = SubmitEmailMarketingUsRegistrationBodyBrandEntityType(d.pop("entity_type"))

        display_name = d.pop("display_name")

        company_name = d.pop("company_name")

        ein = d.pop("ein")

        vertical = d.pop("vertical")

        email = d.pop("email")

        phone = d.pop("phone")

        street = d.pop("street")

        city = d.pop("city")

        state = d.pop("state")

        postal_code = d.pop("postal_code")

        website = d.pop("website")

        country = d.pop("country", UNSET)

        stock_symbol = d.pop("stock_symbol", UNSET)

        stock_exchange = d.pop("stock_exchange", UNSET)

        submit_email_marketing_us_registration_body_brand = cls(
            entity_type=entity_type,
            display_name=display_name,
            company_name=company_name,
            ein=ein,
            vertical=vertical,
            email=email,
            phone=phone,
            street=street,
            city=city,
            state=state,
            postal_code=postal_code,
            website=website,
            country=country,
            stock_symbol=stock_symbol,
            stock_exchange=stock_exchange,
        )

        return submit_email_marketing_us_registration_body_brand
