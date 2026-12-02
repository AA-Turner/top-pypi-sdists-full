from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rule_spec_action import AdsRuleSpecAction
from ..models.ads_rule_spec_comparator import AdsRuleSpecComparator
from ..models.ads_rule_spec_metric import AdsRuleSpecMetric
from ..models.ads_rule_spec_mode import AdsRuleSpecMode
from ..models.ads_rule_spec_window_days import AdsRuleSpecWindowDays
from ..types import UNSET, Unset

T = TypeVar("T", bound="PreviewAdsRuleBody")


@_attrs_define
class PreviewAdsRuleBody:
    """
    Attributes:
        name (str):
        metric (AdsRuleSpecMetric):
        window_days (AdsRuleSpecWindowDays):
        comparator (AdsRuleSpecComparator):
        threshold (int):
        action (AdsRuleSpecAction):
        action_pct (int | None | Unset): The budget step, for budget_down / budget_up only.
        mode (AdsRuleSpecMode | Unset): Default approve: each change waits for a person.
        cooldown_days (int | Unset): Default 7.
        campaign_ids (list[str] | Unset): Campaigns the rule reads; empty = every enabled campaign.
        hour_utc (int | Unset): When its daily schedule fires (default 11, after the morning audit stores yesterday's
            figures).
        enabled (bool | Unset): Default true.
        days (int | Unset): Default 30.
    """

    name: str
    metric: AdsRuleSpecMetric
    window_days: AdsRuleSpecWindowDays
    comparator: AdsRuleSpecComparator
    threshold: int
    action: AdsRuleSpecAction
    action_pct: int | None | Unset = UNSET
    mode: AdsRuleSpecMode | Unset = UNSET
    cooldown_days: int | Unset = UNSET
    campaign_ids: list[str] | Unset = UNSET
    hour_utc: int | Unset = UNSET
    enabled: bool | Unset = UNSET
    days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        metric = self.metric.value

        window_days = self.window_days.value

        comparator = self.comparator.value

        threshold = self.threshold

        action = self.action.value

        action_pct: int | None | Unset
        if isinstance(self.action_pct, Unset):
            action_pct = UNSET
        else:
            action_pct = self.action_pct

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        cooldown_days = self.cooldown_days

        campaign_ids: list[str] | Unset = UNSET
        if not isinstance(self.campaign_ids, Unset):
            campaign_ids = self.campaign_ids

        hour_utc = self.hour_utc

        enabled = self.enabled

        days = self.days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "metric": metric,
                "window_days": window_days,
                "comparator": comparator,
                "threshold": threshold,
                "action": action,
            }
        )
        if action_pct is not UNSET:
            field_dict["action_pct"] = action_pct
        if mode is not UNSET:
            field_dict["mode"] = mode
        if cooldown_days is not UNSET:
            field_dict["cooldown_days"] = cooldown_days
        if campaign_ids is not UNSET:
            field_dict["campaign_ids"] = campaign_ids
        if hour_utc is not UNSET:
            field_dict["hour_utc"] = hour_utc
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if days is not UNSET:
            field_dict["days"] = days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        metric = AdsRuleSpecMetric(d.pop("metric"))

        window_days = AdsRuleSpecWindowDays(d.pop("window_days"))

        comparator = AdsRuleSpecComparator(d.pop("comparator"))

        threshold = d.pop("threshold")

        action = AdsRuleSpecAction(d.pop("action"))

        def _parse_action_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        action_pct = _parse_action_pct(d.pop("action_pct", UNSET))

        _mode = d.pop("mode", UNSET)
        mode: AdsRuleSpecMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = AdsRuleSpecMode(_mode)

        cooldown_days = d.pop("cooldown_days", UNSET)

        campaign_ids = cast(list[str], d.pop("campaign_ids", UNSET))

        hour_utc = d.pop("hour_utc", UNSET)

        enabled = d.pop("enabled", UNSET)

        days = d.pop("days", UNSET)

        preview_ads_rule_body = cls(
            name=name,
            metric=metric,
            window_days=window_days,
            comparator=comparator,
            threshold=threshold,
            action=action,
            action_pct=action_pct,
            mode=mode,
            cooldown_days=cooldown_days,
            campaign_ids=campaign_ids,
            hour_utc=hour_utc,
            enabled=enabled,
            days=days,
        )

        preview_ads_rule_body.additional_properties = d
        return preview_ads_rule_body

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
