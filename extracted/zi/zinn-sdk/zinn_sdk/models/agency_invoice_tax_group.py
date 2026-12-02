from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceTaxGroup")


@_attrs_define
class AgencyInvoiceTaxGroup:
    """One tax line on the document. ⭐ Tax is rounded once per rate GROUP at invoice level, never per line: three £0.01
    lines at 20% are £0.01 of tax together and £0.00 each, and a tax authority expects the figure on the document to be
    the tax actually charged.

        Attributes:
            rate_bps (int):
            taxable_minor (int):
            tax_minor (int):
            tax_rate_id (None | str | Unset): `null` for lines carrying no tax at all — which is not the same as a 0%
                registration.
    """

    rate_bps: int
    taxable_minor: int
    tax_minor: int
    tax_rate_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rate_bps = self.rate_bps

        taxable_minor = self.taxable_minor

        tax_minor = self.tax_minor

        tax_rate_id: None | str | Unset
        if isinstance(self.tax_rate_id, Unset):
            tax_rate_id = UNSET
        else:
            tax_rate_id = self.tax_rate_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rate_bps": rate_bps,
                "taxable_minor": taxable_minor,
                "tax_minor": tax_minor,
            }
        )
        if tax_rate_id is not UNSET:
            field_dict["tax_rate_id"] = tax_rate_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rate_bps = d.pop("rate_bps")

        taxable_minor = d.pop("taxable_minor")

        tax_minor = d.pop("tax_minor")

        def _parse_tax_rate_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        tax_rate_id = _parse_tax_rate_id(d.pop("tax_rate_id", UNSET))

        agency_invoice_tax_group = cls(
            rate_bps=rate_bps,
            taxable_minor=taxable_minor,
            tax_minor=tax_minor,
            tax_rate_id=tax_rate_id,
        )

        agency_invoice_tax_group.additional_properties = d
        return agency_invoice_tax_group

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
