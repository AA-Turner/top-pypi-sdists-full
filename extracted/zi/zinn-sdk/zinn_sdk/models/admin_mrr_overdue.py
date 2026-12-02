from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrOverdue")


@_attrs_define
class AdminMrrOverdue:
    """
    Attributes:
        count (int):
        usd_minor (int | None):
    """

    count: int
    usd_minor: int | None

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        usd_minor: int | None
        usd_minor = self.usd_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "count": count,
                "usd_minor": usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        admin_mrr_overdue = cls(
            count=count,
            usd_minor=usd_minor,
        )

        return admin_mrr_overdue
