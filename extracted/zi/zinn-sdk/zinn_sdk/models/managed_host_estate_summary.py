from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ManagedHostEstateSummary")


@_attrs_define
class ManagedHostEstateSummary:
    """Estate-wide counts for the tiles above the table — the estate, not the first page.

    Attributes:
        hosts (int):
        never_inventoried (int): The number that says the screen may be lying to you. A fleet whose hosts have never
            been read shows zero drift, which is indistinguishable from a fleet that is perfectly current.
        cannot_roll_back (int): Hosts with no restore point, and therefore refused for upgrades.
        behind (int): Hosts with at least one component their repos offer something newer for.
    """

    hosts: int
    never_inventoried: int
    cannot_roll_back: int
    behind: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hosts = self.hosts

        never_inventoried = self.never_inventoried

        cannot_roll_back = self.cannot_roll_back

        behind = self.behind

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hosts": hosts,
                "never_inventoried": never_inventoried,
                "cannot_roll_back": cannot_roll_back,
                "behind": behind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hosts = d.pop("hosts")

        never_inventoried = d.pop("never_inventoried")

        cannot_roll_back = d.pop("cannot_roll_back")

        behind = d.pop("behind")

        managed_host_estate_summary = cls(
            hosts=hosts,
            never_inventoried=never_inventoried,
            cannot_roll_back=cannot_roll_back,
            behind=behind,
        )

        managed_host_estate_summary.additional_properties = d
        return managed_host_estate_summary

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
