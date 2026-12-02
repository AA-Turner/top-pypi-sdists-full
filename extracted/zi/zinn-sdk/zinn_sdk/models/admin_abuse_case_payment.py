from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAbuseCasePayment")


@_attrs_define
class AdminAbuseCasePayment:
    """
    Attributes:
        order (str | Unset):
        amount_minor (int | Unset):
        wallet_minor (int | Unset):
        currency (str | Unset):
        provider (str | Unset):
        status (str | Unset):
    """

    order: str | Unset = UNSET
    amount_minor: int | Unset = UNSET
    wallet_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    provider: str | Unset = UNSET
    status: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order = self.order

        amount_minor = self.amount_minor

        wallet_minor = self.wallet_minor

        currency = self.currency

        provider = self.provider

        status = self.status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if order is not UNSET:
            field_dict["order"] = order
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if wallet_minor is not UNSET:
            field_dict["wallet_minor"] = wallet_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if provider is not UNSET:
            field_dict["provider"] = provider
        if status is not UNSET:
            field_dict["status"] = status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order = d.pop("order", UNSET)

        amount_minor = d.pop("amount_minor", UNSET)

        wallet_minor = d.pop("wallet_minor", UNSET)

        currency = d.pop("currency", UNSET)

        provider = d.pop("provider", UNSET)

        status = d.pop("status", UNSET)

        admin_abuse_case_payment = cls(
            order=order,
            amount_minor=amount_minor,
            wallet_minor=wallet_minor,
            currency=currency,
            provider=provider,
            status=status,
        )

        admin_abuse_case_payment.additional_properties = d
        return admin_abuse_case_payment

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
