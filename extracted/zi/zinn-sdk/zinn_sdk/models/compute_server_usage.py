from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_usage_settlement import ComputeUsageSettlement


T = TypeVar("T", bound="ComputeServerUsage")


@_attrs_define
class ComputeServerUsage:
    """One machine's metered usage for one month, with its ledger check.

    Attributes:
        period (str):
        hours (int): Started hours rated in the month.
        rated_minor (int): Whole minor units rated. A sub-unit remainder is carried, never rounded up.
        settled_minor (int): Net of tax, paid from the balance.
        unsettled_minor (int): Rated and not yet paid.
        currency (str):
        settlements (list[ComputeUsageSettlement]):
        reconciles (bool): Whether hours, settlements, their orders and the balance draws all agree. It is computed from
            four independently written records, never a figure against itself.
        discrepancies (list[str]): Every disagreement found, in words. Empty when `reconciles` is true.
    """

    period: str
    hours: int
    rated_minor: int
    settled_minor: int
    unsettled_minor: int
    currency: str
    settlements: list[ComputeUsageSettlement]
    reconciles: bool
    discrepancies: list[str]

    def to_dict(self) -> dict[str, Any]:
        period = self.period

        hours = self.hours

        rated_minor = self.rated_minor

        settled_minor = self.settled_minor

        unsettled_minor = self.unsettled_minor

        currency = self.currency

        settlements = []
        for settlements_item_data in self.settlements:
            settlements_item = settlements_item_data.to_dict()
            settlements.append(settlements_item)

        reconciles = self.reconciles

        discrepancies = self.discrepancies

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "period": period,
                "hours": hours,
                "rated_minor": rated_minor,
                "settled_minor": settled_minor,
                "unsettled_minor": unsettled_minor,
                "currency": currency,
                "settlements": settlements,
                "reconciles": reconciles,
                "discrepancies": discrepancies,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_usage_settlement import ComputeUsageSettlement  # noqa: PLC0415

        d = dict(src_dict)
        period = d.pop("period")

        hours = d.pop("hours")

        rated_minor = d.pop("rated_minor")

        settled_minor = d.pop("settled_minor")

        unsettled_minor = d.pop("unsettled_minor")

        currency = d.pop("currency")

        settlements = []
        _settlements = d.pop("settlements")
        for settlements_item_data in _settlements:
            settlements_item = ComputeUsageSettlement.from_dict(settlements_item_data)

            settlements.append(settlements_item)

        reconciles = d.pop("reconciles")

        discrepancies = cast(list[str], d.pop("discrepancies"))

        compute_server_usage = cls(
            period=period,
            hours=hours,
            rated_minor=rated_minor,
            settled_minor=settled_minor,
            unsettled_minor=unsettled_minor,
            currency=currency,
            settlements=settlements,
            reconciles=reconciles,
            discrepancies=discrepancies,
        )

        return compute_server_usage
