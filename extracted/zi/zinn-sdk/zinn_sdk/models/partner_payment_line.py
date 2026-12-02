from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerPaymentLine")


@_attrs_define
class PartnerPaymentLine:
    """
    Attributes:
        domain (str): The domain name, or — on a hosting order — the line's description.
        years (int):
        amount (str): Formatted for the page's locale.
        amount_minor (int):
        term (str | Unset): Only on a non-domain line: how it is billed ("Monthly", "One-off"), localised. Shown in
            place of `years`.
    """

    domain: str
    years: int
    amount: str
    amount_minor: int
    term: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        years = self.years

        amount = self.amount

        amount_minor = self.amount_minor

        term = self.term

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "years": years,
                "amount": amount,
                "amount_minor": amount_minor,
            }
        )
        if term is not UNSET:
            field_dict["term"] = term

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        years = d.pop("years")

        amount = d.pop("amount")

        amount_minor = d.pop("amount_minor")

        term = d.pop("term", UNSET)

        partner_payment_line = cls(
            domain=domain,
            years=years,
            amount=amount,
            amount_minor=amount_minor,
            term=term,
        )

        partner_payment_line.additional_properties = d
        return partner_payment_line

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
