from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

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
        domains_discount_bps (int | Unset): The discount a reseller pays on its own domain registrations and renewals,
            in basis points. Transfers are not discounted; 0 when no rate is in force.
        seo_data_discount_bps (int | Unset): The discount off list on SEO data tools (AI visibility, rank tracking,
            backlink and brand monitoring, keyword research, audits), in basis points: the lowest rate across those
            products, so it holds for every one of them (RS-5-03).
        seo_done_for_you_discount_bps (int | Unset): The discount off list on done-for-you SEO (SEO Autopilot, SEO
            audits and migrations), in basis points: the lowest rate across those products (RS-5-03).
    """

    standard_discount_bps: int
    ai_credits_discount_bps: int
    lines: list[ResellerLineDiscount]
    domains_discount_bps: int | Unset = UNSET
    seo_data_discount_bps: int | Unset = UNSET
    seo_done_for_you_discount_bps: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        standard_discount_bps = self.standard_discount_bps

        ai_credits_discount_bps = self.ai_credits_discount_bps

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        domains_discount_bps = self.domains_discount_bps

        seo_data_discount_bps = self.seo_data_discount_bps

        seo_done_for_you_discount_bps = self.seo_done_for_you_discount_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "standard_discount_bps": standard_discount_bps,
                "ai_credits_discount_bps": ai_credits_discount_bps,
                "lines": lines,
            }
        )
        if domains_discount_bps is not UNSET:
            field_dict["domains_discount_bps"] = domains_discount_bps
        if seo_data_discount_bps is not UNSET:
            field_dict["seo_data_discount_bps"] = seo_data_discount_bps
        if seo_done_for_you_discount_bps is not UNSET:
            field_dict["seo_done_for_you_discount_bps"] = seo_done_for_you_discount_bps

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

        domains_discount_bps = d.pop("domains_discount_bps", UNSET)

        seo_data_discount_bps = d.pop("seo_data_discount_bps", UNSET)

        seo_done_for_you_discount_bps = d.pop("seo_done_for_you_discount_bps", UNSET)

        reseller_terms = cls(
            standard_discount_bps=standard_discount_bps,
            ai_credits_discount_bps=ai_credits_discount_bps,
            lines=lines,
            domains_discount_bps=domains_discount_bps,
            seo_data_discount_bps=seo_data_discount_bps,
            seo_done_for_you_discount_bps=seo_done_for_you_discount_bps,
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
