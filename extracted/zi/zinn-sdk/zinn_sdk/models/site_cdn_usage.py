from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cdn_usage_cap_source import SiteCdnUsageCapSource
from ..models.site_cdn_usage_status import SiteCdnUsageStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cdn_usage_tier import SiteCdnUsageTier


T = TypeVar("T", bound="SiteCdnUsage")


@_attrs_define
class SiteCdnUsage:
    """
    Attributes:
        metered (bool): False on an unmetered CDN (included, no allowance, never paused).
        period (str): The UTC month, `YYYY-MM`. Example: 2026-11.
        spend_micros (int): Provider cost of serving the site this month, in micro-USD.
        cap_micros (int): This month's allowance (default or override, plus top-ups), in micro-USD.
        cap_source (SiteCdnUsageCapSource):
        percent (int):
        status (SiteCdnUsageStatus):
        warn_low_pct (int):
        warn_high_pct (int):
        last_checked_at (datetime.datetime | None):
        tiers (list[SiteCdnUsageTier]):
        staff_preview (bool | Unset): True when the view is metered only because staff turned on a display preview for
            this site (P6e-005). Nothing is metered or charged; top-ups are refused.
    """

    metered: bool
    period: str
    spend_micros: int
    cap_micros: int
    cap_source: SiteCdnUsageCapSource
    percent: int
    status: SiteCdnUsageStatus
    warn_low_pct: int
    warn_high_pct: int
    last_checked_at: datetime.datetime | None
    tiers: list[SiteCdnUsageTier]
    staff_preview: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metered = self.metered

        period = self.period

        spend_micros = self.spend_micros

        cap_micros = self.cap_micros

        cap_source = self.cap_source.value

        percent = self.percent

        status = self.status.value

        warn_low_pct = self.warn_low_pct

        warn_high_pct = self.warn_high_pct

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        tiers = []
        for tiers_item_data in self.tiers:
            tiers_item = tiers_item_data.to_dict()
            tiers.append(tiers_item)

        staff_preview = self.staff_preview

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metered": metered,
                "period": period,
                "spend_micros": spend_micros,
                "cap_micros": cap_micros,
                "cap_source": cap_source,
                "percent": percent,
                "status": status,
                "warn_low_pct": warn_low_pct,
                "warn_high_pct": warn_high_pct,
                "last_checked_at": last_checked_at,
                "tiers": tiers,
            }
        )
        if staff_preview is not UNSET:
            field_dict["staff_preview"] = staff_preview

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_usage_tier import SiteCdnUsageTier  # noqa: PLC0415

        d = dict(src_dict)
        metered = d.pop("metered")

        period = d.pop("period")

        spend_micros = d.pop("spend_micros")

        cap_micros = d.pop("cap_micros")

        cap_source = SiteCdnUsageCapSource(d.pop("cap_source"))

        percent = d.pop("percent")

        status = SiteCdnUsageStatus(d.pop("status"))

        warn_low_pct = d.pop("warn_low_pct")

        warn_high_pct = d.pop("warn_high_pct")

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

        tiers = []
        _tiers = d.pop("tiers")
        for tiers_item_data in _tiers:
            tiers_item = SiteCdnUsageTier.from_dict(tiers_item_data)

            tiers.append(tiers_item)

        staff_preview = d.pop("staff_preview", UNSET)

        site_cdn_usage = cls(
            metered=metered,
            period=period,
            spend_micros=spend_micros,
            cap_micros=cap_micros,
            cap_source=cap_source,
            percent=percent,
            status=status,
            warn_low_pct=warn_low_pct,
            warn_high_pct=warn_high_pct,
            last_checked_at=last_checked_at,
            tiers=tiers,
            staff_preview=staff_preview,
        )

        site_cdn_usage.additional_properties = d
        return site_cdn_usage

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
