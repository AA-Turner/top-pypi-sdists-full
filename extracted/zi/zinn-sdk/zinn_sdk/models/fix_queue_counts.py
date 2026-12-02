from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FixQueueCounts")


@_attrs_define
class FixQueueCounts:
    """
    Attributes:
        open_ (int):
        proposed (int):
        recurred (int):
        claimed (int):
        needs_owner (int):
        closed_last_day (int):
        fixed_last_day (int):
        stale_last_day (int):
    """

    open_: int
    proposed: int
    recurred: int
    claimed: int
    needs_owner: int
    closed_last_day: int
    fixed_last_day: int
    stale_last_day: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        proposed = self.proposed

        recurred = self.recurred

        claimed = self.claimed

        needs_owner = self.needs_owner

        closed_last_day = self.closed_last_day

        fixed_last_day = self.fixed_last_day

        stale_last_day = self.stale_last_day

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "proposed": proposed,
                "recurred": recurred,
                "claimed": claimed,
                "needs_owner": needs_owner,
                "closed_last_day": closed_last_day,
                "fixed_last_day": fixed_last_day,
                "stale_last_day": stale_last_day,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        open_ = d.pop("open")

        proposed = d.pop("proposed")

        recurred = d.pop("recurred")

        claimed = d.pop("claimed")

        needs_owner = d.pop("needs_owner")

        closed_last_day = d.pop("closed_last_day")

        fixed_last_day = d.pop("fixed_last_day")

        stale_last_day = d.pop("stale_last_day")

        fix_queue_counts = cls(
            open_=open_,
            proposed=proposed,
            recurred=recurred,
            claimed=claimed,
            needs_owner=needs_owner,
            closed_last_day=closed_last_day,
            fixed_last_day=fixed_last_day,
            stale_last_day=stale_last_day,
        )

        fix_queue_counts.additional_properties = d
        return fix_queue_counts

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
