from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_plan_rank_check_cadence_type_0_reason import VisibilityPlanRankCheckCadenceType0Reason

T = TypeVar("T", bound="VisibilityPlanRankCheckCadenceType0")


@_attrs_define
class VisibilityPlanRankCheckCadenceType0:
    """How often this organisation's rank phrases are checked right now, and why. `null` when rank tracking is not held.
    Read from the same helper the scheduled sweep asks at the point of spend, so the screen and the sweep cannot
    disagree. A plan whose month-to-date supplier spend, plus the rest of the month's weekly checks at the worst price,
    reaches 50% of what the customer pays for it is checked weekly until the month resets (`reason: budget_reached`,
    with `resumes_at`) — V1's rule since 2026-09-27; rank tracking included by a hosting plan is never budgeted.

        Attributes:
            days (int): Days between scheduled checks — `1` daily, `7` weekly.
            reason (VisibilityPlanRankCheckCadenceType0Reason):
            resumes_at (datetime.datetime | None): When a budget-driven weekly cadence ends (the start of next month).
    """

    days: int
    reason: VisibilityPlanRankCheckCadenceType0Reason
    resumes_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        reason = self.reason.value

        resumes_at: None | str
        if isinstance(self.resumes_at, datetime.datetime):
            resumes_at = self.resumes_at.isoformat()
        else:
            resumes_at = self.resumes_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "reason": reason,
                "resumes_at": resumes_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        days = d.pop("days")

        reason = VisibilityPlanRankCheckCadenceType0Reason(d.pop("reason"))

        def _parse_resumes_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resumes_at_type_0 = datetime.datetime.fromisoformat(data)

                return resumes_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resumes_at = _parse_resumes_at(d.pop("resumes_at"))

        visibility_plan_rank_check_cadence_type_0 = cls(
            days=days,
            reason=reason,
            resumes_at=resumes_at,
        )

        visibility_plan_rank_check_cadence_type_0.additional_properties = d
        return visibility_plan_rank_check_cadence_type_0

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
