from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceManagedSaleStatePurchaseType0")


@_attrs_define
class MarketplaceManagedSaleStatePurchaseType0:
    """
    Attributes:
        id (UUID):
        status (str):
        amount_minor (int):
        currency (str):
        bought_at (datetime.datetime):
    """

    id: UUID
    status: str
    amount_minor: int
    currency: str
    bought_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        bought_at = self.bought_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
                "bought_at": bought_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = d.pop("status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        bought_at = datetime.datetime.fromisoformat(d.pop("bought_at"))

        marketplace_managed_sale_state_purchase_type_0 = cls(
            id=id,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            bought_at=bought_at,
        )

        marketplace_managed_sale_state_purchase_type_0.additional_properties = d
        return marketplace_managed_sale_state_purchase_type_0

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
