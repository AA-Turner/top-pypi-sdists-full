from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdhocChargeOccurrence")


@_attrs_define
class AdhocChargeOccurrence:
    """One billed period of one ad-hoc item — the claim, and the receipt. It exists only because the customer really was
    billed: the row and the order line are written in one transaction, so neither can exist without the other.

        Attributes:
            id (UUID):
            charge_id (UUID):
            due_on (datetime.date):
            order_id (UUID):
            amount_minor (int):
            currency (str):
            paid (bool | None | Unset): Tri-state. `null` means the order could not be read, which is a different fact from
                "not paid".
    """

    id: UUID
    charge_id: UUID
    due_on: datetime.date
    order_id: UUID
    amount_minor: int
    currency: str
    paid: bool | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        charge_id = str(self.charge_id)

        due_on = self.due_on.isoformat()

        order_id = str(self.order_id)

        amount_minor = self.amount_minor

        currency = self.currency

        paid: bool | None | Unset
        if isinstance(self.paid, Unset):
            paid = UNSET
        else:
            paid = self.paid

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "charge_id": charge_id,
                "due_on": due_on,
                "order_id": order_id,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if paid is not UNSET:
            field_dict["paid"] = paid

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        charge_id = UUID(d.pop("charge_id"))

        due_on = datetime.date.fromisoformat(d.pop("due_on"))

        order_id = UUID(d.pop("order_id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        def _parse_paid(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        paid = _parse_paid(d.pop("paid", UNSET))

        adhoc_charge_occurrence = cls(
            id=id,
            charge_id=charge_id,
            due_on=due_on,
            order_id=order_id,
            amount_minor=amount_minor,
            currency=currency,
            paid=paid,
        )

        adhoc_charge_occurrence.additional_properties = d
        return adhoc_charge_occurrence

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
