from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_search_result import DomainSearchResult


T = TypeVar("T", bound="DomainSearchProgress")


@_attrs_define
class DomainSearchProgress:
    """An asynchronous domain search: the rows answered so far, in the order the names were asked for, and the names still
    being checked. Poll again after `poll_after_ms` while `complete` is false.

        Attributes:
            search_id (str): The id to poll with. Lives for 10 minutes; bound to the caller.
            complete (bool): True once every name has an answer (`pending` is empty).
            results (list[DomainSearchResult]):
            pending (list[str]): The names whose registrar check has not answered yet.
            poll_after_ms (int | None): How long to wait before the next poll; `null` once complete.
    """

    search_id: str
    complete: bool
    results: list[DomainSearchResult]
    pending: list[str]
    poll_after_ms: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        search_id = self.search_id

        complete = self.complete

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        pending = self.pending

        poll_after_ms: int | None
        poll_after_ms = self.poll_after_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "search_id": search_id,
                "complete": complete,
                "results": results,
                "pending": pending,
                "poll_after_ms": poll_after_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_search_result import DomainSearchResult  # noqa: PLC0415

        d = dict(src_dict)
        search_id = d.pop("search_id")

        complete = d.pop("complete")

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = DomainSearchResult.from_dict(results_item_data)

            results.append(results_item)

        pending = cast(list[str], d.pop("pending"))

        def _parse_poll_after_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        poll_after_ms = _parse_poll_after_ms(d.pop("poll_after_ms"))

        domain_search_progress = cls(
            search_id=search_id,
            complete=complete,
            results=results,
            pending=pending,
            poll_after_ms=poll_after_ms,
        )

        domain_search_progress.additional_properties = d
        return domain_search_progress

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
