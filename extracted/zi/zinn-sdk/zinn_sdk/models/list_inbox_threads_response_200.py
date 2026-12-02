from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.inbox_thread import InboxThread


T = TypeVar("T", bound="ListInboxThreadsResponse200")


@_attrs_define
class ListInboxThreadsResponse200:
    """
    Attributes:
        threads (list[InboxThread]):
    """

    threads: list[InboxThread]

    def to_dict(self) -> dict[str, Any]:
        threads = []
        for threads_item_data in self.threads:
            threads_item = threads_item_data.to_dict()
            threads.append(threads_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "threads": threads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.inbox_thread import InboxThread  # noqa: PLC0415

        d = dict(src_dict)
        threads = []
        _threads = d.pop("threads")
        for threads_item_data in _threads:
            threads_item = InboxThread.from_dict(threads_item_data)

            threads.append(threads_item)

        list_inbox_threads_response_200 = cls(
            threads=threads,
        )

        return list_inbox_threads_response_200
