from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_request_cost import SiteRequestCost
    from ..models.site_slow_request import SiteSlowRequest


T = TypeVar("T", bound="SiteSlowRequestBreakdown")


@_attrs_define
class SiteSlowRequestBreakdown:
    """A traced request together with what it spent its time on.

    Attributes:
        request (SiteSlowRequest): One real request this site served, as measured on the machine by CloudLinux X-Ray
            (or, on a customer's own panel server, by its timed access log).

            ⛔ There is deliberately no visitor IP address here. The vendor's payload carries one; it is dropped at the parse
            boundary and no field for it exists at any layer beneath this schema.
        costs (list[SiteRequestCost]): The costs, heaviest first.
    """

    request: SiteSlowRequest
    costs: list[SiteRequestCost]

    def to_dict(self) -> dict[str, Any]:
        request = self.request.to_dict()

        costs = []
        for costs_item_data in self.costs:
            costs_item = costs_item_data.to_dict()
            costs.append(costs_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "request": request,
                "costs": costs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_request_cost import SiteRequestCost  # noqa: PLC0415
        from ..models.site_slow_request import SiteSlowRequest  # noqa: PLC0415

        d = dict(src_dict)
        request = SiteSlowRequest.from_dict(d.pop("request"))

        costs = []
        _costs = d.pop("costs")
        for costs_item_data in _costs:
            costs_item = SiteRequestCost.from_dict(costs_item_data)

            costs.append(costs_item)

        site_slow_request_breakdown = cls(
            request=request,
            costs=costs,
        )

        return site_slow_request_breakdown
