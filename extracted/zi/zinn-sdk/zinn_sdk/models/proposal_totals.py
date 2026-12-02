from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ProposalTotals")


@_attrs_define
class ProposalTotals:
    """
    Attributes:
        subtotal_minor (int):
        tax_minor (int | None): The tax the invoice will charge, from the same calculator. `null` when it cannot be said
            yet (no country, provider unavailable) — never a zero that reads as "no tax".
        total_minor (int | None):
    """

    subtotal_minor: int
    tax_minor: int | None
    total_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subtotal_minor = self.subtotal_minor

        tax_minor: int | None
        tax_minor = self.tax_minor

        total_minor: int | None
        total_minor = self.total_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subtotal_minor = d.pop("subtotal_minor")

        def _parse_tax_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        tax_minor = _parse_tax_minor(d.pop("tax_minor"))

        def _parse_total_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total_minor = _parse_total_minor(d.pop("total_minor"))

        proposal_totals = cls(
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
        )

        proposal_totals.additional_properties = d
        return proposal_totals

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
