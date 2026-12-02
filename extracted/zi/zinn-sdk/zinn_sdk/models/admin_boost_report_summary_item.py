from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.admin_boost_report_summary_item_product import AdminBoostReportSummaryItemProduct

if TYPE_CHECKING:
    from ..models.admin_boost_report_summary_item_mrr_item import AdminBoostReportSummaryItemMrrItem


T = TypeVar("T", bound="AdminBoostReportSummaryItem")


@_attrs_define
class AdminBoostReportSummaryItem:
    """
    Attributes:
        product (AdminBoostReportSummaryItemProduct):
        level (int):
        active (int):
        comps (int):
        mrr (list[AdminBoostReportSummaryItemMrrItem]):
        new (int):
        changed (int):
        cancelled (int):
        lapsed (int):
    """

    product: AdminBoostReportSummaryItemProduct
    level: int
    active: int
    comps: int
    mrr: list[AdminBoostReportSummaryItemMrrItem]
    new: int
    changed: int
    cancelled: int
    lapsed: int

    def to_dict(self) -> dict[str, Any]:
        product = self.product.value

        level = self.level

        active = self.active

        comps = self.comps

        mrr = []
        for mrr_item_data in self.mrr:
            mrr_item = mrr_item_data.to_dict()
            mrr.append(mrr_item)

        new = self.new

        changed = self.changed

        cancelled = self.cancelled

        lapsed = self.lapsed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product": product,
                "level": level,
                "active": active,
                "comps": comps,
                "mrr": mrr,
                "new": new,
                "changed": changed,
                "cancelled": cancelled,
                "lapsed": lapsed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_boost_report_summary_item_mrr_item import AdminBoostReportSummaryItemMrrItem  # noqa: PLC0415

        d = dict(src_dict)
        product = AdminBoostReportSummaryItemProduct(d.pop("product"))

        level = d.pop("level")

        active = d.pop("active")

        comps = d.pop("comps")

        mrr = []
        _mrr = d.pop("mrr")
        for mrr_item_data in _mrr:
            mrr_item = AdminBoostReportSummaryItemMrrItem.from_dict(mrr_item_data)

            mrr.append(mrr_item)

        new = d.pop("new")

        changed = d.pop("changed")

        cancelled = d.pop("cancelled")

        lapsed = d.pop("lapsed")

        admin_boost_report_summary_item = cls(
            product=product,
            level=level,
            active=active,
            comps=comps,
            mrr=mrr,
            new=new,
            changed=changed,
            cancelled=cancelled,
            lapsed=lapsed,
        )

        return admin_boost_report_summary_item
