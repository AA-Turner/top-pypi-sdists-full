from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.proposal_invoice_kind import ProposalInvoiceKind

T = TypeVar("T", bound="ProposalInvoice")


@_attrs_define
class ProposalInvoice:
    """
    Attributes:
        kind (ProposalInvoiceKind):
        reference (str):
        status (str):
        paid (bool):
        total_minor (int):
        currency (str):
        pay_url (None | str):
    """

    kind: ProposalInvoiceKind
    reference: str
    status: str
    paid: bool
    total_minor: int
    currency: str
    pay_url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        reference = self.reference

        status = self.status

        paid = self.paid

        total_minor = self.total_minor

        currency = self.currency

        pay_url: None | str
        pay_url = self.pay_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "reference": reference,
                "status": status,
                "paid": paid,
                "total_minor": total_minor,
                "currency": currency,
                "pay_url": pay_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ProposalInvoiceKind(d.pop("kind"))

        reference = d.pop("reference")

        status = d.pop("status")

        paid = d.pop("paid")

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        def _parse_pay_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        pay_url = _parse_pay_url(d.pop("pay_url"))

        proposal_invoice = cls(
            kind=kind,
            reference=reference,
            status=status,
            paid=paid,
            total_minor=total_minor,
            currency=currency,
            pay_url=pay_url,
        )

        proposal_invoice.additional_properties = d
        return proposal_invoice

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
