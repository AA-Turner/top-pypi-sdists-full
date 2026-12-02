from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProposalLine")


@_attrs_define
class ProposalLine:
    """
    Attributes:
        title (str):
        unit_amount_minor (int): NET price per unit in minor units (§2.8).
        total_minor (int):
        description (str | Unset):
        quantity (int | Unset):  Default: 1.
    """

    title: str
    unit_amount_minor: int
    total_minor: int
    description: str | Unset = UNSET
    quantity: int | Unset = 1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        unit_amount_minor = self.unit_amount_minor

        total_minor = self.total_minor

        description = self.description

        quantity = self.quantity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "unit_amount_minor": unit_amount_minor,
                "total_minor": total_minor,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if quantity is not UNSET:
            field_dict["quantity"] = quantity

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        unit_amount_minor = d.pop("unit_amount_minor")

        total_minor = d.pop("total_minor")

        description = d.pop("description", UNSET)

        quantity = d.pop("quantity", UNSET)

        proposal_line = cls(
            title=title,
            unit_amount_minor=unit_amount_minor,
            total_minor=total_minor,
            description=description,
            quantity=quantity,
        )

        proposal_line.additional_properties = d
        return proposal_line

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
