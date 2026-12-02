from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiSiteAgentTier")


@_attrs_define
class AiSiteAgentTier:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        min_sites (int): Lowest site count this tier applies to. An organization gets the tier with the highest
            `min_sites` at or below its site count.
        checks_per_month (int):
        is_active (bool):
    """

    id: UUID
    name: str
    min_sites: int
    checks_per_month: int
    is_active: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        min_sites = self.min_sites

        checks_per_month = self.checks_per_month

        is_active = self.is_active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "min_sites": min_sites,
                "checks_per_month": checks_per_month,
                "is_active": is_active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        min_sites = d.pop("min_sites")

        checks_per_month = d.pop("checks_per_month")

        is_active = d.pop("is_active")

        ai_site_agent_tier = cls(
            id=id,
            name=name,
            min_sites=min_sites,
            checks_per_month=checks_per_month,
            is_active=is_active,
        )

        ai_site_agent_tier.additional_properties = d
        return ai_site_agent_tier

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
