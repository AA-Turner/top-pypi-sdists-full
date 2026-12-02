from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteStorageLapseType0")


@_attrs_define
class SiteStorageLapseType0:
    """Set while a pack that ended is still in use: the site keeps its space until `deadline`, after which only new growth
    stops. Files are never deleted.

        Attributes:
            since (datetime.datetime):
            deadline (datetime.datetime):
            growth_blocked (bool):
    """

    since: datetime.datetime
    deadline: datetime.datetime
    growth_blocked: bool

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        deadline = self.deadline.isoformat()

        growth_blocked = self.growth_blocked

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "since": since,
                "deadline": deadline,
                "growth_blocked": growth_blocked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        since = datetime.datetime.fromisoformat(d.pop("since"))

        deadline = datetime.datetime.fromisoformat(d.pop("deadline"))

        growth_blocked = d.pop("growth_blocked")

        site_storage_lapse_type_0 = cls(
            since=since,
            deadline=deadline,
            growth_blocked=growth_blocked,
        )

        return site_storage_lapse_type_0
