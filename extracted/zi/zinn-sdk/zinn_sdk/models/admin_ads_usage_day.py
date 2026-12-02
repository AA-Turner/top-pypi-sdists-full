from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAdsUsageDay")


@_attrs_define
class AdminAdsUsageDay:
    """
    Attributes:
        day (datetime.date):
        ops (int): Operations as Google counts them (a search is one, its later pages free; one per mutate operation).
        requests (int):
        deferred (int): Requests our bucket refused (deferred to Google's reset).
        exhausted (int): Requests Google refused with RESOURCE_EXHAUSTED (B11).
    """

    day: datetime.date
    ops: int
    requests: int
    deferred: int
    exhausted: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        ops = self.ops

        requests = self.requests

        deferred = self.deferred

        exhausted = self.exhausted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "ops": ops,
                "requests": requests,
                "deferred": deferred,
                "exhausted": exhausted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        ops = d.pop("ops")

        requests = d.pop("requests")

        deferred = d.pop("deferred")

        exhausted = d.pop("exhausted")

        admin_ads_usage_day = cls(
            day=day,
            ops=ops,
            requests=requests,
            deferred=deferred,
            exhausted=exhausted,
        )

        admin_ads_usage_day.additional_properties = d
        return admin_ads_usage_day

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
