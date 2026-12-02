from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoice_tax_group import AgencyInvoiceTaxGroup


T = TypeVar("T", bound="AgencyInvoiceTotals")


@_attrs_define
class AgencyInvoiceTotals:
    """
    Attributes:
        subtotal_minor (int):
        tax_minor (int):
        total_minor (int):
        line_totals_minor (list[int] | Unset):
        discount_minor (int | Unset):
        tax_groups (list[AgencyInvoiceTaxGroup] | Unset):
    """

    subtotal_minor: int
    tax_minor: int
    total_minor: int
    line_totals_minor: list[int] | Unset = UNSET
    discount_minor: int | Unset = UNSET
    tax_groups: list[AgencyInvoiceTaxGroup] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        line_totals_minor: list[int] | Unset = UNSET
        if not isinstance(self.line_totals_minor, Unset):
            line_totals_minor = self.line_totals_minor

        discount_minor = self.discount_minor

        tax_groups: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tax_groups, Unset):
            tax_groups = []
            for tax_groups_item_data in self.tax_groups:
                tax_groups_item = tax_groups_item_data.to_dict()
                tax_groups.append(tax_groups_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
            }
        )
        if line_totals_minor is not UNSET:
            field_dict["line_totals_minor"] = line_totals_minor
        if discount_minor is not UNSET:
            field_dict["discount_minor"] = discount_minor
        if tax_groups is not UNSET:
            field_dict["tax_groups"] = tax_groups

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_tax_group import AgencyInvoiceTaxGroup  # noqa: PLC0415

        d = dict(src_dict)
        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        line_totals_minor = cast(list[int], d.pop("line_totals_minor", UNSET))

        discount_minor = d.pop("discount_minor", UNSET)

        _tax_groups = d.pop("tax_groups", UNSET)
        tax_groups: list[AgencyInvoiceTaxGroup] | Unset = UNSET
        if _tax_groups is not UNSET:
            tax_groups = []
            for tax_groups_item_data in _tax_groups:
                tax_groups_item = AgencyInvoiceTaxGroup.from_dict(tax_groups_item_data)

                tax_groups.append(tax_groups_item)

        agency_invoice_totals = cls(
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            line_totals_minor=line_totals_minor,
            discount_minor=discount_minor,
            tax_groups=tax_groups,
        )

        agency_invoice_totals.additional_properties = d
        return agency_invoice_totals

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
