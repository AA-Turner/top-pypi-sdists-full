from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerFairUse")


@_attrs_define
class ResellerFairUse:
    """
    Attributes:
        on_fair_use_tier (bool):
        grace_days (int): Days over the level before new sites are refused.
        storage_gb (float | Unset): Storage used now over you and your clients, in GB.
        disk_gb_allowed (int | None | Unset): The tier's fair-use storage in GB.
        visits (int | Unset): Billable visits over the last 30 days.
        visits_allowed (int | None | Unset): The tier's fair-use visits a month.
        percent_used (int | Unset): The higher of the two percentages.
        sites (int | Unset):
        unmeasured_sites (int | Unset): Sites with no disk reading yet (unknown, not zero).
        over_since (datetime.datetime | None | Unset):
        new_sites_refused_from (datetime.datetime | None | Unset):
        new_sites_refused (bool | Unset):
    """

    on_fair_use_tier: bool
    grace_days: int
    storage_gb: float | Unset = UNSET
    disk_gb_allowed: int | None | Unset = UNSET
    visits: int | Unset = UNSET
    visits_allowed: int | None | Unset = UNSET
    percent_used: int | Unset = UNSET
    sites: int | Unset = UNSET
    unmeasured_sites: int | Unset = UNSET
    over_since: datetime.datetime | None | Unset = UNSET
    new_sites_refused_from: datetime.datetime | None | Unset = UNSET
    new_sites_refused: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        on_fair_use_tier = self.on_fair_use_tier

        grace_days = self.grace_days

        storage_gb = self.storage_gb

        disk_gb_allowed: int | None | Unset
        if isinstance(self.disk_gb_allowed, Unset):
            disk_gb_allowed = UNSET
        else:
            disk_gb_allowed = self.disk_gb_allowed

        visits = self.visits

        visits_allowed: int | None | Unset
        if isinstance(self.visits_allowed, Unset):
            visits_allowed = UNSET
        else:
            visits_allowed = self.visits_allowed

        percent_used = self.percent_used

        sites = self.sites

        unmeasured_sites = self.unmeasured_sites

        over_since: None | str | Unset
        if isinstance(self.over_since, Unset):
            over_since = UNSET
        elif isinstance(self.over_since, datetime.datetime):
            over_since = self.over_since.isoformat()
        else:
            over_since = self.over_since

        new_sites_refused_from: None | str | Unset
        if isinstance(self.new_sites_refused_from, Unset):
            new_sites_refused_from = UNSET
        elif isinstance(self.new_sites_refused_from, datetime.datetime):
            new_sites_refused_from = self.new_sites_refused_from.isoformat()
        else:
            new_sites_refused_from = self.new_sites_refused_from

        new_sites_refused = self.new_sites_refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "on_fair_use_tier": on_fair_use_tier,
                "grace_days": grace_days,
            }
        )
        if storage_gb is not UNSET:
            field_dict["storage_gb"] = storage_gb
        if disk_gb_allowed is not UNSET:
            field_dict["disk_gb_allowed"] = disk_gb_allowed
        if visits is not UNSET:
            field_dict["visits"] = visits
        if visits_allowed is not UNSET:
            field_dict["visits_allowed"] = visits_allowed
        if percent_used is not UNSET:
            field_dict["percent_used"] = percent_used
        if sites is not UNSET:
            field_dict["sites"] = sites
        if unmeasured_sites is not UNSET:
            field_dict["unmeasured_sites"] = unmeasured_sites
        if over_since is not UNSET:
            field_dict["over_since"] = over_since
        if new_sites_refused_from is not UNSET:
            field_dict["new_sites_refused_from"] = new_sites_refused_from
        if new_sites_refused is not UNSET:
            field_dict["new_sites_refused"] = new_sites_refused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        on_fair_use_tier = d.pop("on_fair_use_tier")

        grace_days = d.pop("grace_days")

        storage_gb = d.pop("storage_gb", UNSET)

        def _parse_disk_gb_allowed(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_gb_allowed = _parse_disk_gb_allowed(d.pop("disk_gb_allowed", UNSET))

        visits = d.pop("visits", UNSET)

        def _parse_visits_allowed(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        visits_allowed = _parse_visits_allowed(d.pop("visits_allowed", UNSET))

        percent_used = d.pop("percent_used", UNSET)

        sites = d.pop("sites", UNSET)

        unmeasured_sites = d.pop("unmeasured_sites", UNSET)

        def _parse_over_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                over_since_type_0 = datetime.datetime.fromisoformat(data)

                return over_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        over_since = _parse_over_since(d.pop("over_since", UNSET))

        def _parse_new_sites_refused_from(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                new_sites_refused_from_type_0 = datetime.datetime.fromisoformat(data)

                return new_sites_refused_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        new_sites_refused_from = _parse_new_sites_refused_from(d.pop("new_sites_refused_from", UNSET))

        new_sites_refused = d.pop("new_sites_refused", UNSET)

        reseller_fair_use = cls(
            on_fair_use_tier=on_fair_use_tier,
            grace_days=grace_days,
            storage_gb=storage_gb,
            disk_gb_allowed=disk_gb_allowed,
            visits=visits,
            visits_allowed=visits_allowed,
            percent_used=percent_used,
            sites=sites,
            unmeasured_sites=unmeasured_sites,
            over_since=over_since,
            new_sites_refused_from=new_sites_refused_from,
            new_sites_refused=new_sites_refused,
        )

        reseller_fair_use.additional_properties = d
        return reseller_fair_use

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
