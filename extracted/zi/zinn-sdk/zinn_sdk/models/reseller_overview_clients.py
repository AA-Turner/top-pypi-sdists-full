from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewClients")


@_attrs_define
class ResellerOverviewClients:
    """
    Attributes:
        count (int): Open client accounts (active and suspended); closed ones are in closed_count.
        closed_count (int):
        site_count (int): Live sites across your whole client subtree (your own organization excluded).
        manage_route (str):
    """

    count: int
    closed_count: int
    site_count: int
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        closed_count = self.closed_count

        site_count = self.site_count

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "closed_count": closed_count,
                "site_count": site_count,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        closed_count = d.pop("closed_count")

        site_count = d.pop("site_count")

        manage_route = d.pop("manage_route")

        reseller_overview_clients = cls(
            count=count,
            closed_count=closed_count,
            site_count=site_count,
            manage_route=manage_route,
        )

        reseller_overview_clients.additional_properties = d
        return reseller_overview_clients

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
