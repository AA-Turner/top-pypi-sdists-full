from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminFootprintOverviewLast24H")


@_attrs_define
class AdminFootprintOverviewLast24H:
    """
    Attributes:
        scheduled (int):
        check_now (int):
        public (int):
    """

    scheduled: int
    check_now: int
    public: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scheduled = self.scheduled

        check_now = self.check_now

        public = self.public

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scheduled": scheduled,
                "check_now": check_now,
                "public": public,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scheduled = d.pop("scheduled")

        check_now = d.pop("check_now")

        public = d.pop("public")

        admin_footprint_overview_last_24h = cls(
            scheduled=scheduled,
            check_now=check_now,
            public=public,
        )

        admin_footprint_overview_last_24h.additional_properties = d
        return admin_footprint_overview_last_24h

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
