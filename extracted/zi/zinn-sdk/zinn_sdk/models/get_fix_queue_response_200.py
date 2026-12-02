from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.fix_queue_counts import FixQueueCounts
    from ..models.fix_queue_item import FixQueueItem


T = TypeVar("T", bound="GetFixQueueResponse200")


@_attrs_define
class GetFixQueueResponse200:
    """
    Attributes:
        counts (FixQueueCounts):
        open_ (list[FixQueueItem]):
    """

    counts: FixQueueCounts
    open_: list[FixQueueItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        counts = self.counts.to_dict()

        open_ = []
        for open_item_data in self.open_:
            open_item = open_item_data.to_dict()
            open_.append(open_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "counts": counts,
                "open": open_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fix_queue_counts import FixQueueCounts  # noqa: PLC0415
        from ..models.fix_queue_item import FixQueueItem  # noqa: PLC0415

        d = dict(src_dict)
        counts = FixQueueCounts.from_dict(d.pop("counts"))

        open_ = []
        _open_ = d.pop("open")
        for open_item_data in _open_:
            open_item = FixQueueItem.from_dict(open_item_data)

            open_.append(open_item)

        get_fix_queue_response_200 = cls(
            counts=counts,
            open_=open_,
        )

        get_fix_queue_response_200.additional_properties = d
        return get_fix_queue_response_200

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
