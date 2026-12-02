from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrScheduledUnbilled")


@_attrs_define
class AdminMrrScheduledUnbilled:
    """Contracted recurring charges counted in the figure that were never billed yet (standard MRR, DAY-0024). Already
    inside usd_minor; shown so it is not read as money received.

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

        admin_mrr_scheduled_unbilled = cls(
            count=count,
            usd_minor=usd_minor,
        )

        return admin_mrr_scheduled_unbilled
