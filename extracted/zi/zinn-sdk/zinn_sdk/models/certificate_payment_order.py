from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="CertificatePaymentOrder")


@_attrs_define
class CertificatePaymentOrder:
    """The commerce order a certificate is paid through.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        human_ref (str): The order reference the customer sees on the payment dialog and invoice.
        status (str): The order status. `pending_payment` and `payment_failed` are still payable; `paid`, `fulfilling`,
            `completed` and `partially_fulfilled` mean the certificate is paid for and its signing request may be sent; any
            other status (a cancelled or refunded order) is neither.
        total_minor (int): Total including tax, in the currency's minor units.
        currency (str): ISO 4217 code.
    """

    id: UUID
    human_ref: str
    status: str
    total_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        human_ref = self.human_ref

        status = self.status

        total_minor = self.total_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "human_ref": human_ref,
                "status": status,
                "total_minor": total_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        human_ref = d.pop("human_ref")

        status = d.pop("status")

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        certificate_payment_order = cls(
            id=id,
            human_ref=human_ref,
            status=status,
            total_minor=total_minor,
            currency=currency,
        )

        return certificate_payment_order
