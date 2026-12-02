from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_line_discount import ResellerLineDiscount


T = TypeVar("T", bound="ResellerTerms")


@_attrs_define
class ResellerTerms:
    """
    Attributes:
        standard_discount_bps (int): The discount off list on every line with no rate of its own, in basis points.
        ai_credits_discount_bps (int): The discount on AI credit packs, in basis points.
        lines (list[ResellerLineDiscount]):
    """

    standard_discount_bps: int
    ai_credits_discount_bps: int
    lines: list[ResellerLineDiscount]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        standard_discount_bps = self.standard_discount_bps

        ai_credits_discount_bps = self.ai_credits_discount_bps

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "standard_discount_bps": standard_discount_bps,
                "ai_credits_discount_bps": ai_credits_discount_bps,
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_line_discount import ResellerLineDiscount  # noqa: PLC0415

        d = dict(src_dict)
        standard_discount_bps = d.pop("standard_discount_bps")

        ai_credits_discount_bps = d.pop("ai_credits_discount_bps")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = ResellerLineDiscount.from_dict(lines_item_data)

            lines.append(lines_item)

        reseller_terms = cls(
            standard_discount_bps=standard_discount_bps,
            ai_credits_discount_bps=ai_credits_discount_bps,
            lines=lines,
        )

        reseller_terms.additional_properties = d
        return reseller_terms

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
