from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LeadsSuppressionAddResponse200")


@_attrs_define
class LeadsSuppressionAddResponse200:
    """
    Attributes:
        total (int):
        addresses (int):
        domains (int):
        added (int):
        skipped (int):
    """

    total: int
    addresses: int
    domains: int
    added: int
    skipped: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        addresses = self.addresses

        domains = self.domains

        added = self.added

        skipped = self.skipped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "addresses": addresses,
                "domains": domains,
                "added": added,
                "skipped": skipped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        addresses = d.pop("addresses")

        domains = d.pop("domains")

        added = d.pop("added")

        skipped = d.pop("skipped")

        leads_suppression_add_response_200 = cls(
            total=total,
            addresses=addresses,
            domains=domains,
            added=added,
            skipped=skipped,
        )

        leads_suppression_add_response_200.additional_properties = d
        return leads_suppression_add_response_200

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
