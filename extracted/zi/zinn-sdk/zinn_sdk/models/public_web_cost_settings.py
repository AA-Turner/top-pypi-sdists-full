from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicWebCostSettings")


@_attrs_define
class PublicWebCostSettings:
    """The public website's cost alert thresholds (docs/815 section 8).

    Attributes:
        monthly_estimate_alert_usd (int): Alert when the ESTIMATED month (list price) passes this, in whole US dollars.
        cpu_ms_per_day_ceiling (int): Alert when one day's Worker CPU passes this many milliseconds.
        rise_percent (int): Alert when a day is more than this percent above its own 7-day average.
        real_client_exceeded_memory (int): Alert when more renders than this a day fail of memory for a real client.
        probe_cpu_ms_per_day_budget (int): Our OWN probes' daily budget (the post-deploy sample, the sitemap
            indexability sweep, the docs coverage, the SEO audit): alert when they use more Worker CPU-ms in a day than
            this. Reported on its own line so our cost is never read as visitors' (docs/815 section 8g).
        email_enabled (bool): Off = the check still runs and records its digest, but sends no e-mail.
        updated_by (str):
        updated_at (datetime.datetime | None):
    """

    monthly_estimate_alert_usd: int
    cpu_ms_per_day_ceiling: int
    rise_percent: int
    real_client_exceeded_memory: int
    probe_cpu_ms_per_day_budget: int
    email_enabled: bool
    updated_by: str
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        monthly_estimate_alert_usd = self.monthly_estimate_alert_usd

        cpu_ms_per_day_ceiling = self.cpu_ms_per_day_ceiling

        rise_percent = self.rise_percent

        real_client_exceeded_memory = self.real_client_exceeded_memory

        probe_cpu_ms_per_day_budget = self.probe_cpu_ms_per_day_budget

        email_enabled = self.email_enabled

        updated_by = self.updated_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "monthly_estimate_alert_usd": monthly_estimate_alert_usd,
                "cpu_ms_per_day_ceiling": cpu_ms_per_day_ceiling,
                "rise_percent": rise_percent,
                "real_client_exceeded_memory": real_client_exceeded_memory,
                "probe_cpu_ms_per_day_budget": probe_cpu_ms_per_day_budget,
                "email_enabled": email_enabled,
                "updated_by": updated_by,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        monthly_estimate_alert_usd = d.pop("monthly_estimate_alert_usd")

        cpu_ms_per_day_ceiling = d.pop("cpu_ms_per_day_ceiling")

        rise_percent = d.pop("rise_percent")

        real_client_exceeded_memory = d.pop("real_client_exceeded_memory")

        probe_cpu_ms_per_day_budget = d.pop("probe_cpu_ms_per_day_budget")

        email_enabled = d.pop("email_enabled")

        updated_by = d.pop("updated_by")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        public_web_cost_settings = cls(
            monthly_estimate_alert_usd=monthly_estimate_alert_usd,
            cpu_ms_per_day_ceiling=cpu_ms_per_day_ceiling,
            rise_percent=rise_percent,
            real_client_exceeded_memory=real_client_exceeded_memory,
            probe_cpu_ms_per_day_budget=probe_cpu_ms_per_day_budget,
            email_enabled=email_enabled,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        public_web_cost_settings.additional_properties = d
        return public_web_cost_settings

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
