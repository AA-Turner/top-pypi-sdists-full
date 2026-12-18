from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_guard_tier import SeoGuardTier

if TYPE_CHECKING:
    from ..models.seo_guard_incident import SeoGuardIncident


T = TypeVar("T", bound="SeoGuard")


@_attrs_define
class SeoGuard:
    """
    Attributes:
        enabled (bool):
        site_url (str):
        key_urls (list[str]):
        max_key_urls (int):
        tier (SeoGuardTier):
        interval_minutes (int): 1440 on Free, 15 on a confirmed Pro licence.
        pro_until (datetime.datetime | None):
        last_checked_at (datetime.datetime | None):
        next_check_at (datetime.datetime | None):
        incidents (list[SeoGuardIncident]): Every open problem, and those fixed in the last 30 days.
    """

    enabled: bool
    site_url: str
    key_urls: list[str]
    max_key_urls: int
    tier: SeoGuardTier
    interval_minutes: int
    pro_until: datetime.datetime | None
    last_checked_at: datetime.datetime | None
    next_check_at: datetime.datetime | None
    incidents: list[SeoGuardIncident]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        site_url = self.site_url

        key_urls = self.key_urls

        max_key_urls = self.max_key_urls

        tier = self.tier.value

        interval_minutes = self.interval_minutes

        pro_until: None | str
        if isinstance(self.pro_until, datetime.datetime):
            pro_until = self.pro_until.isoformat()
        else:
            pro_until = self.pro_until

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        next_check_at: None | str
        if isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        incidents = []
        for incidents_item_data in self.incidents:
            incidents_item = incidents_item_data.to_dict()
            incidents.append(incidents_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "site_url": site_url,
                "key_urls": key_urls,
                "max_key_urls": max_key_urls,
                "tier": tier,
                "interval_minutes": interval_minutes,
                "pro_until": pro_until,
                "last_checked_at": last_checked_at,
                "next_check_at": next_check_at,
                "incidents": incidents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_guard_incident import SeoGuardIncident  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        site_url = d.pop("site_url")

        key_urls = cast(list[str], d.pop("key_urls"))

        max_key_urls = d.pop("max_key_urls")

        tier = SeoGuardTier(d.pop("tier"))

        interval_minutes = d.pop("interval_minutes")

        def _parse_pro_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pro_until_type_0 = datetime.datetime.fromisoformat(data)

                return pro_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        pro_until = _parse_pro_until(d.pop("pro_until"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        def _parse_next_check_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at"))

        incidents = []
        _incidents = d.pop("incidents")
        for incidents_item_data in _incidents:
            incidents_item = SeoGuardIncident.from_dict(incidents_item_data)

            incidents.append(incidents_item)

        seo_guard = cls(
            enabled=enabled,
            site_url=site_url,
            key_urls=key_urls,
            max_key_urls=max_key_urls,
            tier=tier,
            interval_minutes=interval_minutes,
            pro_until=pro_until,
            last_checked_at=last_checked_at,
            next_check_at=next_check_at,
            incidents=incidents,
        )

        seo_guard.additional_properties = d
        return seo_guard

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
