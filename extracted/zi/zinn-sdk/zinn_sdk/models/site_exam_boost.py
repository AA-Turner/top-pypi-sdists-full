from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.exam_boost_booking import ExamBoostBooking
    from ..models.exam_boost_limits import ExamBoostLimits
    from ..models.exam_boost_money import ExamBoostMoney


T = TypeVar("T", bound="SiteExamBoost")


@_attrs_define
class SiteExamBoost:
    """Exam Boost for one Moodle site (s1014, docs/1160 §8).

    Attributes:
        site_id (UUID):
        offered (bool):
        free_available (bool):
        next_free_on (datetime.datetime | None):
        price (ExamBoostMoney | None):
        duration_days (int):
        multiplier (int):
        max_lead_days (int):
        plan_limits (ExamBoostLimits | None):
        boosted_limits (ExamBoostLimits | None):
        current (ExamBoostBooking | None):
        history (list[ExamBoostBooking]):
    """

    site_id: UUID
    offered: bool
    free_available: bool
    next_free_on: datetime.datetime | None
    price: ExamBoostMoney | None
    duration_days: int
    multiplier: int
    max_lead_days: int
    plan_limits: ExamBoostLimits | None
    boosted_limits: ExamBoostLimits | None
    current: ExamBoostBooking | None
    history: list[ExamBoostBooking]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.exam_boost_booking import ExamBoostBooking  # noqa: PLC0415
        from ..models.exam_boost_limits import ExamBoostLimits  # noqa: PLC0415
        from ..models.exam_boost_money import ExamBoostMoney  # noqa: PLC0415

        site_id = str(self.site_id)

        offered = self.offered

        free_available = self.free_available

        next_free_on: None | str
        if isinstance(self.next_free_on, datetime.datetime):
            next_free_on = self.next_free_on.isoformat()
        else:
            next_free_on = self.next_free_on

        price: dict[str, Any] | None
        if isinstance(self.price, ExamBoostMoney):
            price = self.price.to_dict()
        else:
            price = self.price

        duration_days = self.duration_days

        multiplier = self.multiplier

        max_lead_days = self.max_lead_days

        plan_limits: dict[str, Any] | None
        if isinstance(self.plan_limits, ExamBoostLimits):
            plan_limits = self.plan_limits.to_dict()
        else:
            plan_limits = self.plan_limits

        boosted_limits: dict[str, Any] | None
        if isinstance(self.boosted_limits, ExamBoostLimits):
            boosted_limits = self.boosted_limits.to_dict()
        else:
            boosted_limits = self.boosted_limits

        current: dict[str, Any] | None
        if isinstance(self.current, ExamBoostBooking):
            current = self.current.to_dict()
        else:
            current = self.current

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "offered": offered,
                "free_available": free_available,
                "next_free_on": next_free_on,
                "price": price,
                "duration_days": duration_days,
                "multiplier": multiplier,
                "max_lead_days": max_lead_days,
                "plan_limits": plan_limits,
                "boosted_limits": boosted_limits,
                "current": current,
                "history": history,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.exam_boost_booking import ExamBoostBooking  # noqa: PLC0415
        from ..models.exam_boost_limits import ExamBoostLimits  # noqa: PLC0415
        from ..models.exam_boost_money import ExamBoostMoney  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        offered = d.pop("offered")

        free_available = d.pop("free_available")

        def _parse_next_free_on(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_free_on_type_0 = datetime.datetime.fromisoformat(data)

                return next_free_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_free_on = _parse_next_free_on(d.pop("next_free_on"))

        def _parse_price(data: object) -> ExamBoostMoney | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = ExamBoostMoney.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostMoney | None, data)

        price = _parse_price(d.pop("price"))

        duration_days = d.pop("duration_days")

        multiplier = d.pop("multiplier")

        max_lead_days = d.pop("max_lead_days")

        def _parse_plan_limits(data: object) -> ExamBoostLimits | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_limits_type_1 = ExamBoostLimits.from_dict(data)

                return plan_limits_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostLimits | None, data)

        plan_limits = _parse_plan_limits(d.pop("plan_limits"))

        def _parse_boosted_limits(data: object) -> ExamBoostLimits | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                boosted_limits_type_1 = ExamBoostLimits.from_dict(data)

                return boosted_limits_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostLimits | None, data)

        boosted_limits = _parse_boosted_limits(d.pop("boosted_limits"))

        def _parse_current(data: object) -> ExamBoostBooking | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_type_1 = ExamBoostBooking.from_dict(data)

                return current_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostBooking | None, data)

        current = _parse_current(d.pop("current"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = ExamBoostBooking.from_dict(history_item_data)

            history.append(history_item)

        site_exam_boost = cls(
            site_id=site_id,
            offered=offered,
            free_available=free_available,
            next_free_on=next_free_on,
            price=price,
            duration_days=duration_days,
            multiplier=multiplier,
            max_lead_days=max_lead_days,
            plan_limits=plan_limits,
            boosted_limits=boosted_limits,
            current=current,
            history=history,
        )

        site_exam_boost.additional_properties = d
        return site_exam_boost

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
