from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SurveyTargeting")


@_attrs_define
class SurveyTargeting:
    """WHERE and WHEN a survey appears — the owner's *"decide which pages they pop up on"*. Stored inside the vendor's
    record but evaluated entirely by us.

        Attributes:
            routes (list[str] | Unset): Route patterns matched against the app's own pathname. `*` is the only wildcard and
                is matched as a GLOB, never compiled to a regular expression — these come from an admin form, and `new
                RegExp(pattern)` on that input is a catastrophic-backtracking denial of service pointed at the customer's
                browser. ⛔ EMPTY MEANS EVERY ROUTE.
            events (list[str] | Unset): Event names that ARM the survey. Empty means no trigger is needed. ⛔ Events arm;
                routes scope. A survey with events and no routes appears wherever the customer happens to be when the event
                fires.
            sampling_percent (int | Unset): Percentage of eligible people who see it. The client's die is a stable hash of
                the person and the survey, never a fresh random — a fresh roll on every render makes a customer at 10% near-
                certain to be picked over a session.
            wait_period_days (int | Unset): Days before the same person may see ANY survey again.
            responses_limit (int | None | Unset):
    """

    routes: list[str] | Unset = UNSET
    events: list[str] | Unset = UNSET
    sampling_percent: int | Unset = UNSET
    wait_period_days: int | Unset = UNSET
    responses_limit: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        routes: list[str] | Unset = UNSET
        if not isinstance(self.routes, Unset):
            routes = self.routes

        events: list[str] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = self.events

        sampling_percent = self.sampling_percent

        wait_period_days = self.wait_period_days

        responses_limit: int | None | Unset
        if isinstance(self.responses_limit, Unset):
            responses_limit = UNSET
        else:
            responses_limit = self.responses_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if routes is not UNSET:
            field_dict["routes"] = routes
        if events is not UNSET:
            field_dict["events"] = events
        if sampling_percent is not UNSET:
            field_dict["sampling_percent"] = sampling_percent
        if wait_period_days is not UNSET:
            field_dict["wait_period_days"] = wait_period_days
        if responses_limit is not UNSET:
            field_dict["responses_limit"] = responses_limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        routes = cast(list[str], d.pop("routes", UNSET))

        events = cast(list[str], d.pop("events", UNSET))

        sampling_percent = d.pop("sampling_percent", UNSET)

        wait_period_days = d.pop("wait_period_days", UNSET)

        def _parse_responses_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        responses_limit = _parse_responses_limit(d.pop("responses_limit", UNSET))

        survey_targeting = cls(
            routes=routes,
            events=events,
            sampling_percent=sampling_percent,
            wait_period_days=wait_period_days,
            responses_limit=responses_limit,
        )

        survey_targeting.additional_properties = d
        return survey_targeting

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
