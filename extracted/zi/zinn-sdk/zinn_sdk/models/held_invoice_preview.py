from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.held_invoice_preview_lines_item import HeldInvoicePreviewLinesItem


T = TypeVar("T", bound="HeldInvoicePreview")


@_attrs_define
class HeldInvoicePreview:
    """
    Attributes:
        net_minor (int):
        tax_minor (int):
        total_minor (int):
        lines (list[HeldInvoicePreviewLinesItem]):
    """

    net_minor: int
    tax_minor: int
    total_minor: int
    lines: list[HeldInvoicePreviewLinesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        net_minor = self.net_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "net_minor": net_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.held_invoice_preview_lines_item import HeldInvoicePreviewLinesItem  # noqa: PLC0415

        d = dict(src_dict)
        net_minor = d.pop("net_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = HeldInvoicePreviewLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        held_invoice_preview = cls(
            net_minor=net_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            lines=lines,
        )

        held_invoice_preview.additional_properties = d
        return held_invoice_preview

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
