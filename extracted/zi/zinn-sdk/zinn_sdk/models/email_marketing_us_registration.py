from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.email_marketing_us_registration_country import EmailMarketingUsRegistrationCountry
from ..models.email_marketing_us_registration_reason_code import EmailMarketingUsRegistrationReasonCode
from ..models.email_marketing_us_registration_status import EmailMarketingUsRegistrationStatus

T = TypeVar("T", bound="EmailMarketingUsRegistration")


@_attrs_define
class EmailMarketingUsRegistration:
    """
    Attributes:
        id (UUID):
        country (EmailMarketingUsRegistrationCountry):
        status (EmailMarketingUsRegistrationStatus): `submitting` and `pending` are shown as waiting; `approved` means
            US is open to this organisation from `phone_number`; `rejected` and `lapsed` carry a `reason_code`.
        test (bool): A test registration (free, never sent to the carriers, never opens US).
        brand_name (str):
        usecase (str):
        reason_code (EmailMarketingUsRegistrationReasonCode):
        vendor_reason (None | str): The provider's own sentence (English), shown as a quotation.
        phone_number (None | str):
        price_usd_micros (int):
        refunded_usd_micros (int):
        paid_through (datetime.datetime | None):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    country: EmailMarketingUsRegistrationCountry
    status: EmailMarketingUsRegistrationStatus
    test: bool
    brand_name: str
    usecase: str
    reason_code: EmailMarketingUsRegistrationReasonCode
    vendor_reason: None | str
    phone_number: None | str
    price_usd_micros: int
    refunded_usd_micros: int
    paid_through: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        country = self.country.value

        status = self.status.value

        test = self.test

        brand_name = self.brand_name

        usecase = self.usecase

        reason_code = self.reason_code.value

        vendor_reason: None | str
        vendor_reason = self.vendor_reason

        phone_number: None | str
        phone_number = self.phone_number

        price_usd_micros = self.price_usd_micros

        refunded_usd_micros = self.refunded_usd_micros

        paid_through: None | str
        if isinstance(self.paid_through, datetime.datetime):
            paid_through = self.paid_through.isoformat()
        else:
            paid_through = self.paid_through

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "country": country,
                "status": status,
                "test": test,
                "brand_name": brand_name,
                "usecase": usecase,
                "reason_code": reason_code,
                "vendor_reason": vendor_reason,
                "phone_number": phone_number,
                "price_usd_micros": price_usd_micros,
                "refunded_usd_micros": refunded_usd_micros,
                "paid_through": paid_through,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        country = EmailMarketingUsRegistrationCountry(d.pop("country"))

        status = EmailMarketingUsRegistrationStatus(d.pop("status"))

        test = d.pop("test")

        brand_name = d.pop("brand_name")

        usecase = d.pop("usecase")

        reason_code = EmailMarketingUsRegistrationReasonCode(d.pop("reason_code"))

        def _parse_vendor_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        vendor_reason = _parse_vendor_reason(d.pop("vendor_reason"))

        def _parse_phone_number(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        phone_number = _parse_phone_number(d.pop("phone_number"))

        price_usd_micros = d.pop("price_usd_micros")

        refunded_usd_micros = d.pop("refunded_usd_micros")

        def _parse_paid_through(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_through_type_0 = datetime.datetime.fromisoformat(data)

                return paid_through_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        paid_through = _parse_paid_through(d.pop("paid_through"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        email_marketing_us_registration = cls(
            id=id,
            country=country,
            status=status,
            test=test,
            brand_name=brand_name,
            usecase=usecase,
            reason_code=reason_code,
            vendor_reason=vendor_reason,
            phone_number=phone_number,
            price_usd_micros=price_usd_micros,
            refunded_usd_micros=refunded_usd_micros,
            paid_through=paid_through,
            created_at=created_at,
            updated_at=updated_at,
        )

        return email_marketing_us_registration
