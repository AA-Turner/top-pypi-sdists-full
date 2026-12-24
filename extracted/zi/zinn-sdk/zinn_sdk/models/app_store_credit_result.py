from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.app_store_credit_result_status import AppStoreCreditResultStatus

T = TypeVar("T", bound="AppStoreCreditResult")


@_attrs_define
class AppStoreCreditResult:
    """The outcome of crediting one App Store transaction.

    Attributes:
        status (AppStoreCreditResultStatus):
        transaction_id (str):
        product_id (str):
        amount_minor (int):
        currency (str):
    """

    status: AppStoreCreditResultStatus
    transaction_id: str
    product_id: str
    amount_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        transaction_id = self.transaction_id

        product_id = self.product_id

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "transaction_id": transaction_id,
                "product_id": product_id,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = AppStoreCreditResultStatus(d.pop("status"))

        transaction_id = d.pop("transaction_id")

        product_id = d.pop("product_id")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        app_store_credit_result = cls(
            status=status,
            transaction_id=transaction_id,
            product_id=product_id,
            amount_minor=amount_minor,
            currency=currency,
        )

        app_store_credit_result.additional_properties = d
        return app_store_credit_result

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
