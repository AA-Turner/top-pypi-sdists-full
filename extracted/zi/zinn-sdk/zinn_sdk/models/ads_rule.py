from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rule_mode import AdsRuleMode
from ..models.ads_rule_schedule_state import AdsRuleScheduleState

if TYPE_CHECKING:
    from ..models.ads_rule_run import AdsRuleRun


T = TypeVar("T", bound="AdsRule")


@_attrs_define
class AdsRule:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        name (str):
        metric (str):
        window_days (int):
        comparator (str):
        threshold (int):
        currency (str): The account currency a money threshold is in.
        action (str):
        action_pct (int | None):
        mode (AdsRuleMode):
        cooldown_days (int):
        campaign_ids (list[str]):
        hour_utc (int):
        enabled (bool):
        schedule_id (str): The rule's own Temporal schedule.
        schedule_state (AdsRuleScheduleState): `pending`/`error`: the schedule could not be written yet; the next daily
            audit writes it.
        created_by (str):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        last_run (AdsRuleRun | None):
    """

    id: UUID
    connection_id: UUID
    name: str
    metric: str
    window_days: int
    comparator: str
    threshold: int
    currency: str
    action: str
    action_pct: int | None
    mode: AdsRuleMode
    cooldown_days: int
    campaign_ids: list[str]
    hour_utc: int
    enabled: bool
    schedule_id: str
    schedule_state: AdsRuleScheduleState
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    last_run: AdsRuleRun | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_rule_run import AdsRuleRun  # noqa: PLC0415

        id = str(self.id)

        connection_id = str(self.connection_id)

        name = self.name

        metric = self.metric

        window_days = self.window_days

        comparator = self.comparator

        threshold = self.threshold

        currency = self.currency

        action = self.action

        action_pct: int | None
        action_pct = self.action_pct

        mode = self.mode.value

        cooldown_days = self.cooldown_days

        campaign_ids = self.campaign_ids

        hour_utc = self.hour_utc

        enabled = self.enabled

        schedule_id = self.schedule_id

        schedule_state = self.schedule_state.value

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        last_run: dict[str, Any] | None
        if isinstance(self.last_run, AdsRuleRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "name": name,
                "metric": metric,
                "window_days": window_days,
                "comparator": comparator,
                "threshold": threshold,
                "currency": currency,
                "action": action,
                "action_pct": action_pct,
                "mode": mode,
                "cooldown_days": cooldown_days,
                "campaign_ids": campaign_ids,
                "hour_utc": hour_utc,
                "enabled": enabled,
                "schedule_id": schedule_id,
                "schedule_state": schedule_state,
                "created_by": created_by,
                "created_at": created_at,
                "updated_at": updated_at,
                "last_run": last_run,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_rule_run import AdsRuleRun  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        name = d.pop("name")

        metric = d.pop("metric")

        window_days = d.pop("window_days")

        comparator = d.pop("comparator")

        threshold = d.pop("threshold")

        currency = d.pop("currency")

        action = d.pop("action")

        def _parse_action_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        action_pct = _parse_action_pct(d.pop("action_pct"))

        mode = AdsRuleMode(d.pop("mode"))

        cooldown_days = d.pop("cooldown_days")

        campaign_ids = cast(list[str], d.pop("campaign_ids"))

        hour_utc = d.pop("hour_utc")

        enabled = d.pop("enabled")

        schedule_id = d.pop("schedule_id")

        schedule_state = AdsRuleScheduleState(d.pop("schedule_state"))

        created_by = d.pop("created_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_last_run(data: object) -> AdsRuleRun | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_1 = AdsRuleRun.from_dict(data)

                return last_run_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsRuleRun | None, data)

        last_run = _parse_last_run(d.pop("last_run"))

        ads_rule = cls(
            id=id,
            connection_id=connection_id,
            name=name,
            metric=metric,
            window_days=window_days,
            comparator=comparator,
            threshold=threshold,
            currency=currency,
            action=action,
            action_pct=action_pct,
            mode=mode,
            cooldown_days=cooldown_days,
            campaign_ids=campaign_ids,
            hour_utc=hour_utc,
            enabled=enabled,
            schedule_id=schedule_id,
            schedule_state=schedule_state,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            last_run=last_run,
        )

        ads_rule.additional_properties = d
        return ads_rule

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
