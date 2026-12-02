from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_checkout_bill_status import TimeCheckoutBillStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeCheckoutBill")


@_attrs_define
class TimeCheckoutBill:
    """
    Attributes:
        id (UUID):
        reference (str):
        status (TimeCheckoutBillStatus):
        currency (str):
        subtotal_minor (int):
        tax_minor (int):
        total_minor (int):
        pay_url (str): The public page the recipient pays this bill on.
        recipient_email (str | Unset):
        recipient_country (str | Unset):
        sent_at (datetime.datetime | None | Unset):
        paid_at (datetime.datetime | None | Unset):
        voided_at (datetime.datetime | None | Unset):
    """

    id: UUID
    reference: str
    status: TimeCheckoutBillStatus
    currency: str
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    pay_url: str
    recipient_email: str | Unset = UNSET
    recipient_country: str | Unset = UNSET
    sent_at: datetime.datetime | None | Unset = UNSET
    paid_at: datetime.datetime | None | Unset = UNSET
    voided_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        reference = self.reference

        status = self.status.value

        currency = self.currency

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        pay_url = self.pay_url

        recipient_email = self.recipient_email

        recipient_country = self.recipient_country

        sent_at: None | str | Unset
        if isinstance(self.sent_at, Unset):
            sent_at = UNSET
        elif isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        paid_at: None | str | Unset
        if isinstance(self.paid_at, Unset):
            paid_at = UNSET
        elif isinstance(self.paid_at, datetime.datetime):
            paid_at = self.paid_at.isoformat()
        else:
            paid_at = self.paid_at

        voided_at: None | str | Unset
        if isinstance(self.voided_at, Unset):
            voided_at = UNSET
        elif isinstance(self.voided_at, datetime.datetime):
            voided_at = self.voided_at.isoformat()
        else:
            voided_at = self.voided_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "status": status,
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "pay_url": pay_url,
            }
        )
        if recipient_email is not UNSET:
            field_dict["recipient_email"] = recipient_email
        if recipient_country is not UNSET:
            field_dict["recipient_country"] = recipient_country
        if sent_at is not UNSET:
            field_dict["sent_at"] = sent_at
        if paid_at is not UNSET:
            field_dict["paid_at"] = paid_at
        if voided_at is not UNSET:
            field_dict["voided_at"] = voided_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        status = TimeCheckoutBillStatus(d.pop("status"))

        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        pay_url = d.pop("pay_url")

        recipient_email = d.pop("recipient_email", UNSET)

        recipient_country = d.pop("recipient_country", UNSET)

        def _parse_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sent_at = _parse_sent_at(d.pop("sent_at", UNSET))

        def _parse_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paid_at = _parse_paid_at(d.pop("paid_at", UNSET))

        def _parse_voided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                voided_at_type_0 = datetime.datetime.fromisoformat(data)

                return voided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        voided_at = _parse_voided_at(d.pop("voided_at", UNSET))

        time_checkout_bill = cls(
            id=id,
            reference=reference,
            status=status,
            currency=currency,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            pay_url=pay_url,
            recipient_email=recipient_email,
            recipient_country=recipient_country,
            sent_at=sent_at,
            paid_at=paid_at,
            voided_at=voided_at,
        )

        return time_checkout_bill
