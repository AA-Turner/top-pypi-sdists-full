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

T = TypeVar("T", bound="AdsRuleSpec")


@_attrs_define
class AdsRuleSpec:
    """A customer rule (za-196, docs/1006 §46): IF `metric` over the last `window_days` days `comparator` `threshold` THEN
    `action`. Closed sets only. Units of `threshold` by metric: `cost`, `cost_without_conversions`, `cpa` — integer
    minor units of the account currency; `clicks`, `impressions`, `conversions` — whole counts; `ctr`, `conversion_rate`
    — basis points (1% = 100); `roas` — percent (conversion value / cost x 100). A rate with nothing under it (no
    impressions, clicks, conversions or cost) has no reading and never matches. `conversions`, `cpa`, `conversion_rate`
    and `cost_without_conversions` read the RECORDED conversions (every conversion the network recorded, including those
    not used for bidding; Microsoft All conversions), never the narrower biddable figure; a day the network did not
    report has no reading and is never read as zero.

        Attributes:
            name (str | Unset):
            metric (AdsRuleSpecMetric | Unset):
            window_days (AdsRuleSpecWindowDays | Unset):
            comparator (AdsRuleSpecComparator | Unset):
            threshold (int | Unset):
            action (AdsRuleSpecAction | Unset):
            action_pct (int | None | Unset): The budget step, for budget_down / budget_up only.
            mode (AdsRuleSpecMode | Unset): Default approve: each change waits for a person.
            cooldown_days (int | Unset): Default 7.
            campaign_ids (list[str] | Unset): Campaigns the rule reads; empty = every enabled campaign.
            hour_utc (int | Unset): When its daily schedule fires (default 11, after the morning audit stores yesterday's
                figures).
            enabled (bool | Unset): Default true.
    """

    name: str | Unset = UNSET
    metric: AdsRuleSpecMetric | Unset = UNSET
    window_days: AdsRuleSpecWindowDays | Unset = UNSET
    comparator: AdsRuleSpecComparator | Unset = UNSET
    threshold: int | Unset = UNSET
    action: AdsRuleSpecAction | Unset = UNSET
    action_pct: int | None | Unset = UNSET
    mode: AdsRuleSpecMode | Unset = UNSET
    cooldown_days: int | Unset = UNSET
    campaign_ids: list[str] | Unset = UNSET
    hour_utc: int | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        metric: str | Unset = UNSET
        if not isinstance(self.metric, Unset):
            metric = self.metric.value

        window_days: int | Unset = UNSET
        if not isinstance(self.window_days, Unset):
            window_days = self.window_days.value

        comparator: str | Unset = UNSET
        if not isinstance(self.comparator, Unset):
            comparator = self.comparator.value

        threshold = self.threshold

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if metric is not UNSET:
            field_dict["metric"] = metric
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if comparator is not UNSET:
            field_dict["comparator"] = comparator
        if threshold is not UNSET:
            field_dict["threshold"] = threshold
        if action is not UNSET:
            field_dict["action"] = action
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _metric = d.pop("metric", UNSET)
        metric: AdsRuleSpecMetric | Unset
        if isinstance(_metric, Unset):
            metric = UNSET
        else:
            metric = AdsRuleSpecMetric(_metric)

        _window_days = d.pop("window_days", UNSET)
        window_days: AdsRuleSpecWindowDays | Unset
        if isinstance(_window_days, Unset):
            window_days = UNSET
        else:
            window_days = AdsRuleSpecWindowDays(_window_days)

        _comparator = d.pop("comparator", UNSET)
        comparator: AdsRuleSpecComparator | Unset
        if isinstance(_comparator, Unset):
            comparator = UNSET
        else:
            comparator = AdsRuleSpecComparator(_comparator)

        threshold = d.pop("threshold", UNSET)

        _action = d.pop("action", UNSET)
        action: AdsRuleSpecAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = AdsRuleSpecAction(_action)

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

        ads_rule_spec = cls(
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
        )

        ads_rule_spec.additional_properties = d
        return ads_rule_spec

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
