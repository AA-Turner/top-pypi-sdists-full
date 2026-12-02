from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicWebCostSettingsUpdate")


@_attrs_define
class PublicWebCostSettingsUpdate:
    """A partial update of `PublicWebCostSettings`.

    Attributes:
        monthly_estimate_alert_usd (int | Unset):
        cpu_ms_per_day_ceiling (int | Unset):
        rise_percent (int | Unset):
        real_client_exceeded_memory (int | Unset):
        probe_cpu_ms_per_day_budget (int | Unset):
        email_enabled (bool | Unset):
    """

    monthly_estimate_alert_usd: int | Unset = UNSET
    cpu_ms_per_day_ceiling: int | Unset = UNSET
    rise_percent: int | Unset = UNSET
    real_client_exceeded_memory: int | Unset = UNSET
    probe_cpu_ms_per_day_budget: int | Unset = UNSET
    email_enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        monthly_estimate_alert_usd = self.monthly_estimate_alert_usd

        cpu_ms_per_day_ceiling = self.cpu_ms_per_day_ceiling

        rise_percent = self.rise_percent

        real_client_exceeded_memory = self.real_client_exceeded_memory

        probe_cpu_ms_per_day_budget = self.probe_cpu_ms_per_day_budget

        email_enabled = self.email_enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if monthly_estimate_alert_usd is not UNSET:
            field_dict["monthly_estimate_alert_usd"] = monthly_estimate_alert_usd
        if cpu_ms_per_day_ceiling is not UNSET:
            field_dict["cpu_ms_per_day_ceiling"] = cpu_ms_per_day_ceiling
        if rise_percent is not UNSET:
            field_dict["rise_percent"] = rise_percent
        if real_client_exceeded_memory is not UNSET:
            field_dict["real_client_exceeded_memory"] = real_client_exceeded_memory
        if probe_cpu_ms_per_day_budget is not UNSET:
            field_dict["probe_cpu_ms_per_day_budget"] = probe_cpu_ms_per_day_budget
        if email_enabled is not UNSET:
            field_dict["email_enabled"] = email_enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        monthly_estimate_alert_usd = d.pop("monthly_estimate_alert_usd", UNSET)

        cpu_ms_per_day_ceiling = d.pop("cpu_ms_per_day_ceiling", UNSET)

        rise_percent = d.pop("rise_percent", UNSET)

        real_client_exceeded_memory = d.pop("real_client_exceeded_memory", UNSET)

        probe_cpu_ms_per_day_budget = d.pop("probe_cpu_ms_per_day_budget", UNSET)

        email_enabled = d.pop("email_enabled", UNSET)

        public_web_cost_settings_update = cls(
            monthly_estimate_alert_usd=monthly_estimate_alert_usd,
            cpu_ms_per_day_ceiling=cpu_ms_per_day_ceiling,
            rise_percent=rise_percent,
            real_client_exceeded_memory=real_client_exceeded_memory,
            probe_cpu_ms_per_day_budget=probe_cpu_ms_per_day_budget,
            email_enabled=email_enabled,
        )

        public_web_cost_settings_update.additional_properties = d
        return public_web_cost_settings_update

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
