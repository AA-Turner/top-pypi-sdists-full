from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_visitor_day_state import ContainerVisitorDayState

if TYPE_CHECKING:
    from ..models.container_visitor_day_crawlers import ContainerVisitorDayCrawlers


T = TypeVar("T", bound="ContainerVisitorDay")


@_attrs_define
class ContainerVisitorDay:
    """
    Attributes:
        day (datetime.date):
        state (ContainerVisitorDayState):
        people (int | None):
        page_views (int | None):
        requests (int | None):
        search_requests (int | None):
        ai_requests (int | None):
        other_bot_requests (int | None):
        crawlers (ContainerVisitorDayCrawlers): Requests per search or AI crawler, by its key.
    """

    day: datetime.date
    state: ContainerVisitorDayState
    people: int | None
    page_views: int | None
    requests: int | None
    search_requests: int | None
    ai_requests: int | None
    other_bot_requests: int | None
    crawlers: ContainerVisitorDayCrawlers
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        state = self.state.value

        people: int | None
        people = self.people

        page_views: int | None
        page_views = self.page_views

        requests: int | None
        requests = self.requests

        search_requests: int | None
        search_requests = self.search_requests

        ai_requests: int | None
        ai_requests = self.ai_requests

        other_bot_requests: int | None
        other_bot_requests = self.other_bot_requests

        crawlers = self.crawlers.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "state": state,
                "people": people,
                "page_views": page_views,
                "requests": requests,
                "search_requests": search_requests,
                "ai_requests": ai_requests,
                "other_bot_requests": other_bot_requests,
                "crawlers": crawlers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_visitor_day_crawlers import ContainerVisitorDayCrawlers  # noqa: PLC0415

        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        state = ContainerVisitorDayState(d.pop("state"))

        def _parse_people(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        people = _parse_people(d.pop("people"))

        def _parse_page_views(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        page_views = _parse_page_views(d.pop("page_views"))

        def _parse_requests(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        requests = _parse_requests(d.pop("requests"))

        def _parse_search_requests(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        search_requests = _parse_search_requests(d.pop("search_requests"))

        def _parse_ai_requests(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ai_requests = _parse_ai_requests(d.pop("ai_requests"))

        def _parse_other_bot_requests(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        other_bot_requests = _parse_other_bot_requests(d.pop("other_bot_requests"))

        crawlers = ContainerVisitorDayCrawlers.from_dict(d.pop("crawlers"))

        container_visitor_day = cls(
            day=day,
            state=state,
            people=people,
            page_views=page_views,
            requests=requests,
            search_requests=search_requests,
            ai_requests=ai_requests,
            other_bot_requests=other_bot_requests,
            crawlers=crawlers,
        )

        container_visitor_day.additional_properties = d
        return container_visitor_day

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
