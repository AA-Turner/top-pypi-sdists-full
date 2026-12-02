from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite


T = TypeVar("T", bound="PreviewAgencyInvoiceTotalsBody")


@_attrs_define
class PreviewAgencyInvoiceTotalsBody:
    """
    Attributes:
        lines (list[AgencyInvoiceLineWrite]):
    """

    lines: list[AgencyInvoiceLineWrite]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite  # noqa: PLC0415

        d = dict(src_dict)
        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = AgencyInvoiceLineWrite.from_dict(lines_item_data)

            lines.append(lines_item)

        preview_agency_invoice_totals_body = cls(
            lines=lines,
        )

        preview_agency_invoice_totals_body.additional_properties = d
        return preview_agency_invoice_totals_body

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
