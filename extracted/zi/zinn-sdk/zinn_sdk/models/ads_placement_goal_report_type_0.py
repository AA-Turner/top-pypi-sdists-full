from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_placement_goal_report_type_0_verdict import AdsPlacementGoalReportType0Verdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_placement_goal_report_type_0_causes_item import AdsPlacementGoalReportType0CausesItem
    from ..models.ads_placement_goal_report_type_0_price_type_0 import AdsPlacementGoalReportType0PriceType0
    from ..models.ads_placement_goal_report_type_0_proposals_item import AdsPlacementGoalReportType0ProposalsItem


T = TypeVar("T", bound="AdsPlacementGoalReportType0")


@_attrs_define
class AdsPlacementGoalReportType0:
    """The latest measurement and diagnosis (null until the first audit after the goal was set).

    Attributes:
        verdict (AdsPlacementGoalReportType0Verdict):
        measured_pct (float | None): The share measured over the last 7 days, in percent.
        lost_rank_pct (int | None):
        lost_budget_pct (int | None):
        budget_micros (int | None):
        currency (None | str):
        first (None | str): The cause to fix first.
        one_click (bool | None): A proposal a person can apply with one click.
        concentrate (bool | None): The monthly ceiling cannot fund this goal as well: concentrate the budget.
        quality_note (None | str):
        causes (list[AdsPlacementGoalReportType0CausesItem]):
        proposals (list[AdsPlacementGoalReportType0ProposalsItem]):
        price (AdsPlacementGoalReportType0PriceType0 | None): The price of the placement from the network's own
            estimates: the max CPC (cap), the cost per click expected there, the top-of-page clicks a day the keywords can
            give, the budget floor.
        under_10 (bool | None | Unset): Google reports any share under 10% as 0.0999: the share is under 10%, not the
            number.
    """

    verdict: AdsPlacementGoalReportType0Verdict
    measured_pct: float | None
    lost_rank_pct: int | None
    lost_budget_pct: int | None
    budget_micros: int | None
    currency: None | str
    first: None | str
    one_click: bool | None
    concentrate: bool | None
    quality_note: None | str
    causes: list[AdsPlacementGoalReportType0CausesItem]
    proposals: list[AdsPlacementGoalReportType0ProposalsItem]
    price: AdsPlacementGoalReportType0PriceType0 | None
    under_10: bool | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_placement_goal_report_type_0_price_type_0 import AdsPlacementGoalReportType0PriceType0  # noqa: PLC0415

        verdict = self.verdict.value

        measured_pct: float | None
        measured_pct = self.measured_pct

        lost_rank_pct: int | None
        lost_rank_pct = self.lost_rank_pct

        lost_budget_pct: int | None
        lost_budget_pct = self.lost_budget_pct

        budget_micros: int | None
        budget_micros = self.budget_micros

        currency: None | str
        currency = self.currency

        first: None | str
        first = self.first

        one_click: bool | None
        one_click = self.one_click

        concentrate: bool | None
        concentrate = self.concentrate

        quality_note: None | str
        quality_note = self.quality_note

        causes = []
        for causes_item_data in self.causes:
            causes_item = causes_item_data.to_dict()
            causes.append(causes_item)

        proposals = []
        for proposals_item_data in self.proposals:
            proposals_item = proposals_item_data.to_dict()
            proposals.append(proposals_item)

        price: dict[str, Any] | None
        if isinstance(self.price, AdsPlacementGoalReportType0PriceType0):
            price = self.price.to_dict()
        else:
            price = self.price

        under_10: bool | None | Unset
        if isinstance(self.under_10, Unset):
            under_10 = UNSET
        else:
            under_10 = self.under_10

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verdict": verdict,
                "measured_pct": measured_pct,
                "lost_rank_pct": lost_rank_pct,
                "lost_budget_pct": lost_budget_pct,
                "budget_micros": budget_micros,
                "currency": currency,
                "first": first,
                "one_click": one_click,
                "concentrate": concentrate,
                "quality_note": quality_note,
                "causes": causes,
                "proposals": proposals,
                "price": price,
            }
        )
        if under_10 is not UNSET:
            field_dict["under_10"] = under_10

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_placement_goal_report_type_0_causes_item import AdsPlacementGoalReportType0CausesItem  # noqa: PLC0415
        from ..models.ads_placement_goal_report_type_0_price_type_0 import AdsPlacementGoalReportType0PriceType0  # noqa: PLC0415
        from ..models.ads_placement_goal_report_type_0_proposals_item import AdsPlacementGoalReportType0ProposalsItem  # noqa: PLC0415

        d = dict(src_dict)
        verdict = AdsPlacementGoalReportType0Verdict(d.pop("verdict"))

        def _parse_measured_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        measured_pct = _parse_measured_pct(d.pop("measured_pct"))

        def _parse_lost_rank_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        lost_rank_pct = _parse_lost_rank_pct(d.pop("lost_rank_pct"))

        def _parse_lost_budget_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        lost_budget_pct = _parse_lost_budget_pct(d.pop("lost_budget_pct"))

        def _parse_budget_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_micros = _parse_budget_micros(d.pop("budget_micros"))

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        def _parse_first(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        first = _parse_first(d.pop("first"))

        def _parse_one_click(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        one_click = _parse_one_click(d.pop("one_click"))

        def _parse_concentrate(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        concentrate = _parse_concentrate(d.pop("concentrate"))

        def _parse_quality_note(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        quality_note = _parse_quality_note(d.pop("quality_note"))

        causes = []
        _causes = d.pop("causes")
        for causes_item_data in _causes:
            causes_item = AdsPlacementGoalReportType0CausesItem.from_dict(causes_item_data)

            causes.append(causes_item)

        proposals = []
        _proposals = d.pop("proposals")
        for proposals_item_data in _proposals:
            proposals_item = AdsPlacementGoalReportType0ProposalsItem.from_dict(proposals_item_data)

            proposals.append(proposals_item)

        def _parse_price(data: object) -> AdsPlacementGoalReportType0PriceType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_0 = AdsPlacementGoalReportType0PriceType0.from_dict(data)

                return price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsPlacementGoalReportType0PriceType0 | None, data)

        price = _parse_price(d.pop("price"))

        def _parse_under_10(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        under_10 = _parse_under_10(d.pop("under_10", UNSET))

        ads_placement_goal_report_type_0 = cls(
            verdict=verdict,
            measured_pct=measured_pct,
            lost_rank_pct=lost_rank_pct,
            lost_budget_pct=lost_budget_pct,
            budget_micros=budget_micros,
            currency=currency,
            first=first,
            one_click=one_click,
            concentrate=concentrate,
            quality_note=quality_note,
            causes=causes,
            proposals=proposals,
            price=price,
            under_10=under_10,
        )

        ads_placement_goal_report_type_0.additional_properties = d
        return ads_placement_goal_report_type_0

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
