from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_payout_queue_row import MarketplacePayoutQueueRow
    from ..models.marketplace_payout_queue_summary import MarketplacePayoutQueueSummary
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="MarketplacePayoutQueuePage")


@_attrs_define
class MarketplacePayoutQueuePage:
    """
    Attributes:
        data (list[MarketplacePayoutQueueRow]):
        page (PageMeta):
        summary (MarketplacePayoutQueueSummary): ⭐ What makes an empty `data` array readable (CLAUDE.md §2.44). A blind
            endpoint and an empty queue both return no rows; these counts are what tell them apart, and they keep the
            payouts the SELLER must fix separate from the ones an OPERATOR must send.
    """

    data: list[MarketplacePayoutQueueRow]
    page: PageMeta
    summary: MarketplacePayoutQueueSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_queue_row import MarketplacePayoutQueueRow  # noqa: PLC0415
        from ..models.marketplace_payout_queue_summary import MarketplacePayoutQueueSummary  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplacePayoutQueueRow.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        summary = MarketplacePayoutQueueSummary.from_dict(d.pop("summary"))

        marketplace_payout_queue_page = cls(
            data=data,
            page=page,
            summary=summary,
        )

        marketplace_payout_queue_page.additional_properties = d
        return marketplace_payout_queue_page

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
