from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.revenue_analytics_currency import RevenueAnalyticsCurrency
from ..models.revenue_analytics_funnel_dimension import RevenueAnalyticsFunnelDimension
from ..models.revenue_analytics_group import RevenueAnalyticsGroup

if TYPE_CHECKING:
    from ..models.revenue_analytics_current import RevenueAnalyticsCurrent
    from ..models.revenue_analytics_funnel_item import RevenueAnalyticsFunnelItem
    from ..models.revenue_analytics_movement import RevenueAnalyticsMovement
    from ..models.revenue_analytics_roas_item import RevenueAnalyticsRoasItem


T = TypeVar("T", bound="RevenueAnalytics")


@_attrs_define
class RevenueAnalytics:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        currency (RevenueAnalyticsCurrency):
        group (RevenueAnalyticsGroup):
        months (int):
        as_of (datetime.datetime | None):
        latest_month (datetime.date | None):
        latest_month_final (bool):
        total (list[RevenueAnalyticsCurrent]):
        current (list[RevenueAnalyticsCurrent]):
        movement_total (list[RevenueAnalyticsMovement]):
        movement (list[RevenueAnalyticsMovement]):
        funnel_dimension (RevenueAnalyticsFunnelDimension):
        funnel (list[RevenueAnalyticsFunnelItem]):
        roas (list[RevenueAnalyticsRoasItem]):
    """

    since: datetime.date
    until: datetime.date
    currency: RevenueAnalyticsCurrency
    group: RevenueAnalyticsGroup
    months: int
    as_of: datetime.datetime | None
    latest_month: datetime.date | None
    latest_month_final: bool
    total: list[RevenueAnalyticsCurrent]
    current: list[RevenueAnalyticsCurrent]
    movement_total: list[RevenueAnalyticsMovement]
    movement: list[RevenueAnalyticsMovement]
    funnel_dimension: RevenueAnalyticsFunnelDimension
    funnel: list[RevenueAnalyticsFunnelItem]
    roas: list[RevenueAnalyticsRoasItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        currency = self.currency.value

        group = self.group.value

        months = self.months

        as_of: None | str
        if isinstance(self.as_of, datetime.datetime):
            as_of = self.as_of.isoformat()
        else:
            as_of = self.as_of

        latest_month: None | str
        if isinstance(self.latest_month, datetime.date):
            latest_month = self.latest_month.isoformat()
        else:
            latest_month = self.latest_month

        latest_month_final = self.latest_month_final

        total = []
        for total_item_data in self.total:
            total_item = total_item_data.to_dict()
            total.append(total_item)

        current = []
        for current_item_data in self.current:
            current_item = current_item_data.to_dict()
            current.append(current_item)

        movement_total = []
        for movement_total_item_data in self.movement_total:
            movement_total_item = movement_total_item_data.to_dict()
            movement_total.append(movement_total_item)

        movement = []
        for movement_item_data in self.movement:
            movement_item = movement_item_data.to_dict()
            movement.append(movement_item)

        funnel_dimension = self.funnel_dimension.value

        funnel = []
        for funnel_item_data in self.funnel:
            funnel_item = funnel_item_data.to_dict()
            funnel.append(funnel_item)

        roas = []
        for roas_item_data in self.roas:
            roas_item = roas_item_data.to_dict()
            roas.append(roas_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "until": until,
                "currency": currency,
                "group": group,
                "months": months,
                "as_of": as_of,
                "latest_month": latest_month,
                "latest_month_final": latest_month_final,
                "total": total,
                "current": current,
                "movement_total": movement_total,
                "movement": movement,
                "funnel_dimension": funnel_dimension,
                "funnel": funnel,
                "roas": roas,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.revenue_analytics_current import RevenueAnalyticsCurrent  # noqa: PLC0415
        from ..models.revenue_analytics_funnel_item import RevenueAnalyticsFunnelItem  # noqa: PLC0415
        from ..models.revenue_analytics_movement import RevenueAnalyticsMovement  # noqa: PLC0415
        from ..models.revenue_analytics_roas_item import RevenueAnalyticsRoasItem  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        currency = RevenueAnalyticsCurrency(d.pop("currency"))

        group = RevenueAnalyticsGroup(d.pop("group"))

        months = d.pop("months")

        def _parse_as_of(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                as_of_type_0 = datetime.datetime.fromisoformat(data)

                return as_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        as_of = _parse_as_of(d.pop("as_of"))

        def _parse_latest_month(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                latest_month_type_0 = datetime.date.fromisoformat(data)

                return latest_month_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        latest_month = _parse_latest_month(d.pop("latest_month"))

        latest_month_final = d.pop("latest_month_final")

        total = []
        _total = d.pop("total")
        for total_item_data in _total:
            total_item = RevenueAnalyticsCurrent.from_dict(total_item_data)

            total.append(total_item)

        current = []
        _current = d.pop("current")
        for current_item_data in _current:
            current_item = RevenueAnalyticsCurrent.from_dict(current_item_data)

            current.append(current_item)

        movement_total = []
        _movement_total = d.pop("movement_total")
        for movement_total_item_data in _movement_total:
            movement_total_item = RevenueAnalyticsMovement.from_dict(movement_total_item_data)

            movement_total.append(movement_total_item)

        movement = []
        _movement = d.pop("movement")
        for movement_item_data in _movement:
            movement_item = RevenueAnalyticsMovement.from_dict(movement_item_data)

            movement.append(movement_item)

        funnel_dimension = RevenueAnalyticsFunnelDimension(d.pop("funnel_dimension"))

        funnel = []
        _funnel = d.pop("funnel")
        for funnel_item_data in _funnel:
            funnel_item = RevenueAnalyticsFunnelItem.from_dict(funnel_item_data)

            funnel.append(funnel_item)

        roas = []
        _roas = d.pop("roas")
        for roas_item_data in _roas:
            roas_item = RevenueAnalyticsRoasItem.from_dict(roas_item_data)

            roas.append(roas_item)

        revenue_analytics = cls(
            since=since,
            until=until,
            currency=currency,
            group=group,
            months=months,
            as_of=as_of,
            latest_month=latest_month,
            latest_month_final=latest_month_final,
            total=total,
            current=current,
            movement_total=movement_total,
            movement=movement,
            funnel_dimension=funnel_dimension,
            funnel=funnel,
            roas=roas,
        )

        revenue_analytics.additional_properties = d
        return revenue_analytics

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
