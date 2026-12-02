from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerClientCounts")


@_attrs_define
class ResellerClientCounts:
    """How many of your clients are in each status, across the whole list.

    Attributes:
        open_ (int):
        active (int):
        suspended (int):
        closed (int):
        all_ (int):
    """

    open_: int
    active: int
    suspended: int
    closed: int
    all_: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        active = self.active

        suspended = self.suspended

        closed = self.closed

        all_ = self.all_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "active": active,
                "suspended": suspended,
                "closed": closed,
                "all": all_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        open_ = d.pop("open")

        active = d.pop("active")

        suspended = d.pop("suspended")

        closed = d.pop("closed")

        all_ = d.pop("all")

        reseller_client_counts = cls(
            open_=open_,
            active=active,
            suspended=suspended,
            closed=closed,
            all_=all_,
        )

        reseller_client_counts.additional_properties = d
        return reseller_client_counts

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
