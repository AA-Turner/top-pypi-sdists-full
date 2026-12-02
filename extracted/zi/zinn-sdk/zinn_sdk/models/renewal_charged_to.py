from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.renewal_charged_to_kind import RenewalChargedToKind

T = TypeVar("T", bound="RenewalChargedTo")


@_attrs_define
class RenewalChargedTo:
    """
    Attributes:
        kind (RenewalChargedToKind):
        brand (str): Card brand, e.g. visa; empty otherwise.
        last4 (str): Last four card digits; empty otherwise.
        exp_month (int | None):
        exp_year (int | None):
        hint (str): PayPal agreement reference, or the masked crypto e-mail; empty for a card.
    """

    kind: RenewalChargedToKind
    brand: str
    last4: str
    exp_month: int | None
    exp_year: int | None
    hint: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        brand = self.brand

        last4 = self.last4

        exp_month: int | None
        exp_month = self.exp_month

        exp_year: int | None
        exp_year = self.exp_year

        hint = self.hint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "brand": brand,
                "last4": last4,
                "exp_month": exp_month,
                "exp_year": exp_year,
                "hint": hint,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = RenewalChargedToKind(d.pop("kind"))

        brand = d.pop("brand")

        last4 = d.pop("last4")

        def _parse_exp_month(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        exp_month = _parse_exp_month(d.pop("exp_month"))

        def _parse_exp_year(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        exp_year = _parse_exp_year(d.pop("exp_year"))

        hint = d.pop("hint")

        renewal_charged_to = cls(
            kind=kind,
            brand=brand,
            last4=last4,
            exp_month=exp_month,
            exp_year=exp_year,
            hint=hint,
        )

        renewal_charged_to.additional_properties = d
        return renewal_charged_to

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
