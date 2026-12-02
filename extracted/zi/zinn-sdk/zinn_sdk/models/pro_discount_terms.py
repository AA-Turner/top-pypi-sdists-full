from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ProDiscountTerms")


@_attrs_define
class ProDiscountTerms:
    """The hosting-customer discount's terms, read from the plugin registry.

    Attributes:
        percent (int):  Example: 50.
        first_payment_only (bool): Renewals are at the normal price. Example: True.
        code_valid_days (int):  Example: 30.
    """

    percent: int
    first_payment_only: bool
    code_valid_days: int

    def to_dict(self) -> dict[str, Any]:
        percent = self.percent

        first_payment_only = self.first_payment_only

        code_valid_days = self.code_valid_days

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "percent": percent,
                "first_payment_only": first_payment_only,
                "code_valid_days": code_valid_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        percent = d.pop("percent")

        first_payment_only = d.pop("first_payment_only")

        code_valid_days = d.pop("code_valid_days")

        pro_discount_terms = cls(
            percent=percent,
            first_payment_only=first_payment_only,
            code_valid_days=code_valid_days,
        )

        return pro_discount_terms
