from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.guest_post_link_report_summary_by_link_status import GuestPostLinkReportSummaryByLinkStatus
    from ..models.guest_post_link_report_summary_by_state import GuestPostLinkReportSummaryByState
    from ..models.guest_post_link_report_summary_spend_item import GuestPostLinkReportSummarySpendItem


T = TypeVar("T", bound="GuestPostLinkReportSummary")


@_attrs_define
class GuestPostLinkReportSummary:
    """
    Attributes:
        orders (int):
        spend (list[GuestPostLinkReportSummarySpendItem]):
        by_state (GuestPostLinkReportSummaryByState):
        by_link_status (GuestPostLinkReportSummaryByLinkStatus):
        links_live (int):
        links_needing_attention (int):
    """

    orders: int
    spend: list[GuestPostLinkReportSummarySpendItem]
    by_state: GuestPostLinkReportSummaryByState
    by_link_status: GuestPostLinkReportSummaryByLinkStatus
    links_live: int
    links_needing_attention: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        orders = self.orders

        spend = []
        for spend_item_data in self.spend:
            spend_item = spend_item_data.to_dict()
            spend.append(spend_item)

        by_state = self.by_state.to_dict()

        by_link_status = self.by_link_status.to_dict()

        links_live = self.links_live

        links_needing_attention = self.links_needing_attention

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "orders": orders,
                "spend": spend,
                "by_state": by_state,
                "by_link_status": by_link_status,
                "links_live": links_live,
                "links_needing_attention": links_needing_attention,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.guest_post_link_report_summary_by_link_status import GuestPostLinkReportSummaryByLinkStatus  # noqa: PLC0415
        from ..models.guest_post_link_report_summary_by_state import GuestPostLinkReportSummaryByState  # noqa: PLC0415
        from ..models.guest_post_link_report_summary_spend_item import GuestPostLinkReportSummarySpendItem  # noqa: PLC0415

        d = dict(src_dict)
        orders = d.pop("orders")

        spend = []
        _spend = d.pop("spend")
        for spend_item_data in _spend:
            spend_item = GuestPostLinkReportSummarySpendItem.from_dict(spend_item_data)

            spend.append(spend_item)

        by_state = GuestPostLinkReportSummaryByState.from_dict(d.pop("by_state"))

        by_link_status = GuestPostLinkReportSummaryByLinkStatus.from_dict(d.pop("by_link_status"))

        links_live = d.pop("links_live")

        links_needing_attention = d.pop("links_needing_attention")

        guest_post_link_report_summary = cls(
            orders=orders,
            spend=spend,
            by_state=by_state,
            by_link_status=by_link_status,
            links_live=links_live,
            links_needing_attention=links_needing_attention,
        )

        guest_post_link_report_summary.additional_properties = d
        return guest_post_link_report_summary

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
