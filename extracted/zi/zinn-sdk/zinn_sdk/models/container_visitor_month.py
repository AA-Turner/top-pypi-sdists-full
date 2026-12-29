from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_visitor_month_state import ContainerVisitorMonthState

T = TypeVar("T", bound="ContainerVisitorMonth")


@_attrs_define
class ContainerVisitorMonth:
    """One calendar month in UTC. `people` is the daily count of different visitors added up: someone who comes on three
    days counts three times.

        Attributes:
            month (str):
            state (ContainerVisitorMonthState):
            complete (bool): False when some hours could not be measured; the real figures are higher.
            people (int | None):
            page_views (int):
            requests (int):
            search_requests (int):
            ai_requests (int):
            other_bot_requests (int):
    """

    month: str
    state: ContainerVisitorMonthState
    complete: bool
    people: int | None
    page_views: int
    requests: int
    search_requests: int
    ai_requests: int
    other_bot_requests: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month = self.month

        state = self.state.value

        complete = self.complete

        people: int | None
        people = self.people

        page_views = self.page_views

        requests = self.requests

        search_requests = self.search_requests

        ai_requests = self.ai_requests

        other_bot_requests = self.other_bot_requests

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month": month,
                "state": state,
                "complete": complete,
                "people": people,
                "page_views": page_views,
                "requests": requests,
                "search_requests": search_requests,
                "ai_requests": ai_requests,
                "other_bot_requests": other_bot_requests,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        month = d.pop("month")

        state = ContainerVisitorMonthState(d.pop("state"))

        complete = d.pop("complete")

        def _parse_people(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        people = _parse_people(d.pop("people"))

        page_views = d.pop("page_views")

        requests = d.pop("requests")

        search_requests = d.pop("search_requests")

        ai_requests = d.pop("ai_requests")

        other_bot_requests = d.pop("other_bot_requests")

        container_visitor_month = cls(
            month=month,
            state=state,
            complete=complete,
            people=people,
            page_views=page_views,
            requests=requests,
            search_requests=search_requests,
            ai_requests=ai_requests,
            other_bot_requests=other_bot_requests,
        )

        container_visitor_month.additional_properties = d
        return container_visitor_month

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
