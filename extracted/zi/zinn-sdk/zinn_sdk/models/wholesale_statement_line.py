from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WholesaleStatementLine")


@_attrs_define
class WholesaleStatementLine:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_name (str):
        plan_code (str):
        description (str):
        interval (str):
        currency (str):
        list_amount_minor (int):
        discount_bps (int):
        amount_minor (int):
        basis_missing (bool): The catalogue held no list price for this plan in this currency, so the line is carried at
            zero **and flagged** rather than dropped. A silently omitted line is money nobody ever bills and nobody ever
            notices.
    """

    id: UUID
    client_org_id: UUID
    client_name: str
    plan_code: str
    description: str
    interval: str
    currency: str
    list_amount_minor: int
    discount_bps: int
    amount_minor: int
    basis_missing: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        client_org_id = str(self.client_org_id)

        client_name = self.client_name

        plan_code = self.plan_code

        description = self.description

        interval = self.interval

        currency = self.currency

        list_amount_minor = self.list_amount_minor

        discount_bps = self.discount_bps

        amount_minor = self.amount_minor

        basis_missing = self.basis_missing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_org_id": client_org_id,
                "client_name": client_name,
                "plan_code": plan_code,
                "description": description,
                "interval": interval,
                "currency": currency,
                "list_amount_minor": list_amount_minor,
                "discount_bps": discount_bps,
                "amount_minor": amount_minor,
                "basis_missing": basis_missing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_org_id = UUID(d.pop("client_org_id"))

        client_name = d.pop("client_name")

        plan_code = d.pop("plan_code")

        description = d.pop("description")

        interval = d.pop("interval")

        currency = d.pop("currency")

        list_amount_minor = d.pop("list_amount_minor")

        discount_bps = d.pop("discount_bps")

        amount_minor = d.pop("amount_minor")

        basis_missing = d.pop("basis_missing")

        wholesale_statement_line = cls(
            id=id,
            client_org_id=client_org_id,
            client_name=client_name,
            plan_code=plan_code,
            description=description,
            interval=interval,
            currency=currency,
            list_amount_minor=list_amount_minor,
            discount_bps=discount_bps,
            amount_minor=amount_minor,
            basis_missing=basis_missing,
        )

        wholesale_statement_line.additional_properties = d
        return wholesale_statement_line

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
