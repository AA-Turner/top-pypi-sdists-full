from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_seasonal_planner_plans_item_kind import AdsSeasonalPlannerPlansItemKind
from ..models.ads_seasonal_planner_plans_item_source import AdsSeasonalPlannerPlansItemSource
from ..models.ads_seasonal_planner_plans_item_state import AdsSeasonalPlannerPlansItemState

if TYPE_CHECKING:
    from ..models.ads_seasonal_planner_plans_item_budgets_item import AdsSeasonalPlannerPlansItemBudgetsItem


T = TypeVar("T", bound="AdsSeasonalPlannerPlansItem")


@_attrs_define
class AdsSeasonalPlannerPlansItem:
    """
    Attributes:
        id (UUID):
        country (str):
        kind (AdsSeasonalPlannerPlansItemKind):
        starts_on (datetime.date):
        ends_on (datetime.date):
        index_pct (int):
        source (AdsSeasonalPlannerPlansItemSource):
        budget_pct (int): The budget change in percent (negative = lower).
        budgets (list[AdsSeasonalPlannerPlansItemBudgetsItem]):
        bid_modifier_pct (int | None): The seasonality adjustment's conversion-rate modifier in percent.
        bid_ends_on (datetime.date | None):
        state (AdsSeasonalPlannerPlansItemState):
        budget_change_id (None | UUID):
        restore_change_id (None | UUID):
        bid_change_id (None | UUID):
    """

    id: UUID
    country: str
    kind: AdsSeasonalPlannerPlansItemKind
    starts_on: datetime.date
    ends_on: datetime.date
    index_pct: int
    source: AdsSeasonalPlannerPlansItemSource
    budget_pct: int
    budgets: list[AdsSeasonalPlannerPlansItemBudgetsItem]
    bid_modifier_pct: int | None
    bid_ends_on: datetime.date | None
    state: AdsSeasonalPlannerPlansItemState
    budget_change_id: None | UUID
    restore_change_id: None | UUID
    bid_change_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        country = self.country

        kind = self.kind.value

        starts_on = self.starts_on.isoformat()

        ends_on = self.ends_on.isoformat()

        index_pct = self.index_pct

        source = self.source.value

        budget_pct = self.budget_pct

        budgets = []
        for budgets_item_data in self.budgets:
            budgets_item = budgets_item_data.to_dict()
            budgets.append(budgets_item)

        bid_modifier_pct: int | None
        bid_modifier_pct = self.bid_modifier_pct

        bid_ends_on: None | str
        if isinstance(self.bid_ends_on, datetime.date):
            bid_ends_on = self.bid_ends_on.isoformat()
        else:
            bid_ends_on = self.bid_ends_on

        state = self.state.value

        budget_change_id: None | str
        if isinstance(self.budget_change_id, UUID):
            budget_change_id = str(self.budget_change_id)
        else:
            budget_change_id = self.budget_change_id

        restore_change_id: None | str
        if isinstance(self.restore_change_id, UUID):
            restore_change_id = str(self.restore_change_id)
        else:
            restore_change_id = self.restore_change_id

        bid_change_id: None | str
        if isinstance(self.bid_change_id, UUID):
            bid_change_id = str(self.bid_change_id)
        else:
            bid_change_id = self.bid_change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "country": country,
                "kind": kind,
                "starts_on": starts_on,
                "ends_on": ends_on,
                "index_pct": index_pct,
                "source": source,
                "budget_pct": budget_pct,
                "budgets": budgets,
                "bid_modifier_pct": bid_modifier_pct,
                "bid_ends_on": bid_ends_on,
                "state": state,
                "budget_change_id": budget_change_id,
                "restore_change_id": restore_change_id,
                "bid_change_id": bid_change_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_seasonal_planner_plans_item_budgets_item import AdsSeasonalPlannerPlansItemBudgetsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        country = d.pop("country")

        kind = AdsSeasonalPlannerPlansItemKind(d.pop("kind"))

        starts_on = datetime.date.fromisoformat(d.pop("starts_on"))

        ends_on = datetime.date.fromisoformat(d.pop("ends_on"))

        index_pct = d.pop("index_pct")

        source = AdsSeasonalPlannerPlansItemSource(d.pop("source"))

        budget_pct = d.pop("budget_pct")

        budgets = []
        _budgets = d.pop("budgets")
        for budgets_item_data in _budgets:
            budgets_item = AdsSeasonalPlannerPlansItemBudgetsItem.from_dict(budgets_item_data)

            budgets.append(budgets_item)

        def _parse_bid_modifier_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bid_modifier_pct = _parse_bid_modifier_pct(d.pop("bid_modifier_pct"))

        def _parse_bid_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                bid_ends_on_type_0 = datetime.date.fromisoformat(data)

                return bid_ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        bid_ends_on = _parse_bid_ends_on(d.pop("bid_ends_on"))

        state = AdsSeasonalPlannerPlansItemState(d.pop("state"))

        def _parse_budget_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                budget_change_id_type_0 = UUID(data)

                return budget_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        budget_change_id = _parse_budget_change_id(d.pop("budget_change_id"))

        def _parse_restore_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_change_id_type_0 = UUID(data)

                return restore_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        restore_change_id = _parse_restore_change_id(d.pop("restore_change_id"))

        def _parse_bid_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                bid_change_id_type_0 = UUID(data)

                return bid_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        bid_change_id = _parse_bid_change_id(d.pop("bid_change_id"))

        ads_seasonal_planner_plans_item = cls(
            id=id,
            country=country,
            kind=kind,
            starts_on=starts_on,
            ends_on=ends_on,
            index_pct=index_pct,
            source=source,
            budget_pct=budget_pct,
            budgets=budgets,
            bid_modifier_pct=bid_modifier_pct,
            bid_ends_on=bid_ends_on,
            state=state,
            budget_change_id=budget_change_id,
            restore_change_id=restore_change_id,
            bid_change_id=bid_change_id,
        )

        ads_seasonal_planner_plans_item.additional_properties = d
        return ads_seasonal_planner_plans_item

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
