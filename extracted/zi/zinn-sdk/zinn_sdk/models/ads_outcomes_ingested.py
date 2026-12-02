from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsOutcomesIngested")


@_attrs_define
class AdsOutcomesIngested:
    """
    Attributes:
        created (int):
        updated (int):
        unchanged (int):
        rate_limited (int | Unset): WordPress plugin only, present when above 0: leads dropped because the site sent
            more than 300 in this hour (a spam run against its form). Not retried.
    """

    created: int
    updated: int
    unchanged: int
    rate_limited: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created = self.created

        updated = self.updated

        unchanged = self.unchanged

        rate_limited = self.rate_limited

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created": created,
                "updated": updated,
                "unchanged": unchanged,
            }
        )
        if rate_limited is not UNSET:
            field_dict["rate_limited"] = rate_limited

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        created = d.pop("created")

        updated = d.pop("updated")

        unchanged = d.pop("unchanged")

        rate_limited = d.pop("rate_limited", UNSET)

        ads_outcomes_ingested = cls(
            created=created,
            updated=updated,
            unchanged=unchanged,
            rate_limited=rate_limited,
        )

        ads_outcomes_ingested.additional_properties = d
        return ads_outcomes_ingested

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
