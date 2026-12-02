from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCustomerCreate")


@_attrs_define
class AdminCustomerCreate:
    """
    Attributes:
        name (str):
        currency (str): An enabled ISO-4217 code.
        reason (str):
        country (str | Unset): ISO-3166-1 alpha-2 billing country (tax is destination-rated from it).
        legal_name (str | Unset):
    """

    name: str
    currency: str
    reason: str
    country: str | Unset = UNSET
    legal_name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        currency = self.currency

        reason = self.reason

        country = self.country

        legal_name = self.legal_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "currency": currency,
                "reason": reason,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if legal_name is not UNSET:
            field_dict["legal_name"] = legal_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        currency = d.pop("currency")

        reason = d.pop("reason")

        country = d.pop("country", UNSET)

        legal_name = d.pop("legal_name", UNSET)

        admin_customer_create = cls(
            name=name,
            currency=currency,
            reason=reason,
            country=country,
            legal_name=legal_name,
        )

        return admin_customer_create
