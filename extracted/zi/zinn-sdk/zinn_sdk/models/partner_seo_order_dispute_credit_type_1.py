from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_order_dispute_credit_type_1_statement import PartnerSeoOrderDisputeCreditType1Statement

T = TypeVar("T", bound="PartnerSeoOrderDisputeCreditType1")


@_attrs_define
class PartnerSeoOrderDisputeCreditType1:
    """
    Attributes:
        currency (str):
        amount_minor (int):
        statement (PartnerSeoOrderDisputeCreditType1Statement): Where the credit lands: `internal` = your internal cost
            report (same company, no invoice, no money); `invoice` = your next invoiced statement.
    """

    currency: str
    amount_minor: int
    statement: PartnerSeoOrderDisputeCreditType1Statement
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        amount_minor = self.amount_minor

        statement = self.statement.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "amount_minor": amount_minor,
                "statement": statement,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        statement = PartnerSeoOrderDisputeCreditType1Statement(d.pop("statement"))

        partner_seo_order_dispute_credit_type_1 = cls(
            currency=currency,
            amount_minor=amount_minor,
            statement=statement,
        )

        partner_seo_order_dispute_credit_type_1.additional_properties = d
        return partner_seo_order_dispute_credit_type_1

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
