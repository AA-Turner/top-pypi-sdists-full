from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceVerifiedBadgeSwitch")


@_attrs_define
class MarketplaceVerifiedBadgeSwitch:
    """s1014 L69 (docs/1068 §9) — the Verified badge switch and its two rows.

    Attributes:
        enabled (bool):
        max_age_days (int): How old a reading may be and still earn the badge.
        relevance_boost (int): How many places a freshly verified listing rises in a search's relevance order.
        changed_by (str):
        changed_at (datetime.datetime | None):
        verified_listings (int): Live listings with any qualifying reading.
        fresh_listings (int): Those whose newest reading is fresh enough.
    """

    enabled: bool
    max_age_days: int
    relevance_boost: int
    changed_by: str
    changed_at: datetime.datetime | None
    verified_listings: int
    fresh_listings: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        max_age_days = self.max_age_days

        relevance_boost = self.relevance_boost

        changed_by = self.changed_by

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        verified_listings = self.verified_listings

        fresh_listings = self.fresh_listings

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "max_age_days": max_age_days,
                "relevance_boost": relevance_boost,
                "changed_by": changed_by,
                "changed_at": changed_at,
                "verified_listings": verified_listings,
                "fresh_listings": fresh_listings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        max_age_days = d.pop("max_age_days")

        relevance_boost = d.pop("relevance_boost")

        changed_by = d.pop("changed_by")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        verified_listings = d.pop("verified_listings")

        fresh_listings = d.pop("fresh_listings")

        marketplace_verified_badge_switch = cls(
            enabled=enabled,
            max_age_days=max_age_days,
            relevance_boost=relevance_boost,
            changed_by=changed_by,
            changed_at=changed_at,
            verified_listings=verified_listings,
            fresh_listings=fresh_listings,
        )

        marketplace_verified_badge_switch.additional_properties = d
        return marketplace_verified_badge_switch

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
