from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SelfHealPolicy")


@_attrs_define
class SelfHealPolicy:
    """The self-healers' switchboard (docs/958) — one row, read at every step. `box*` govern dead-box recovery (detection
    needs `boxDownObservations` all-silent readings spanning `boxDownMinSeconds`; at most `boxMaxPowerActionsPerDay`
    power actions per box per 24 h; a provider ticket after `boxPowerWaitSeconds`; a rebuild from backups after
    `boxRebuildAfterSeconds` — automatic only with `boxAutoRebuild`, otherwise staff are paged to approve). `site*`
    govern site self-repair (at most `siteMaxEpisodesPerDay` repair episodes per site per 24 h; customers e-mailed when
    `siteNotifyCustomers`). `htaccess*` govern the `.htaccess` size guard (docs/1252 §2): a site-root `.htaccess` at or
    over `htaccessLimitBytes` opens a case and e-mails the customer; still over after `htaccessGraceHours` the site is
    suspended, biggest first, at most `htaccessMaxSuspensionsPerPass` per hourly pass; it is put back when the file
    shrinks.

        Attributes:
            box_actions_enabled (bool | Unset):
            box_dry_run (bool | Unset):
            box_down_observations (int | Unset):
            box_down_min_seconds (int | Unset):
            box_up_observations (int | Unset):
            box_heartbeat_stale_seconds (int | Unset):
            box_max_power_actions_per_day (int | Unset):
            box_power_wait_seconds (int | Unset):
            box_ticket_email (str | Unset):
            box_rebuild_after_seconds (int | Unset):
            box_auto_rebuild (bool | Unset):
            site_actions_enabled (bool | Unset):
            site_dry_run (bool | Unset):
            site_max_episodes_per_day (int | Unset):
            site_notify_customers (bool | Unset):
            site_plugin_rollback (bool | Unset):
            htaccess_enabled (bool | Unset):
            htaccess_dry_run (bool | Unset):
            htaccess_limit_bytes (int | Unset):
            htaccess_grace_hours (int | Unset):
            htaccess_max_suspensions_per_pass (int | Unset):
            turnstile_autoprotect_enabled (bool | Unset):
            turnstile_new_sites_enabled (bool | Unset):
            turnstile_autoprotect_dry_run (bool | Unset):
            turnstile_held_threshold (int | Unset):
            turnstile_new_site_days (int | Unset):
            turnstile_pool_reserve (int | Unset):
            updated_at (datetime.datetime | None | Unset):
            updated_by (str | Unset):
    """

    box_actions_enabled: bool | Unset = UNSET
    box_dry_run: bool | Unset = UNSET
    box_down_observations: int | Unset = UNSET
    box_down_min_seconds: int | Unset = UNSET
    box_up_observations: int | Unset = UNSET
    box_heartbeat_stale_seconds: int | Unset = UNSET
    box_max_power_actions_per_day: int | Unset = UNSET
    box_power_wait_seconds: int | Unset = UNSET
    box_ticket_email: str | Unset = UNSET
    box_rebuild_after_seconds: int | Unset = UNSET
    box_auto_rebuild: bool | Unset = UNSET
    site_actions_enabled: bool | Unset = UNSET
    site_dry_run: bool | Unset = UNSET
    site_max_episodes_per_day: int | Unset = UNSET
    site_notify_customers: bool | Unset = UNSET
    site_plugin_rollback: bool | Unset = UNSET
    htaccess_enabled: bool | Unset = UNSET
    htaccess_dry_run: bool | Unset = UNSET
    htaccess_limit_bytes: int | Unset = UNSET
    htaccess_grace_hours: int | Unset = UNSET
    htaccess_max_suspensions_per_pass: int | Unset = UNSET
    turnstile_autoprotect_enabled: bool | Unset = UNSET
    turnstile_new_sites_enabled: bool | Unset = UNSET
    turnstile_autoprotect_dry_run: bool | Unset = UNSET
    turnstile_held_threshold: int | Unset = UNSET
    turnstile_new_site_days: int | Unset = UNSET
    turnstile_pool_reserve: int | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    updated_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        box_actions_enabled = self.box_actions_enabled

        box_dry_run = self.box_dry_run

        box_down_observations = self.box_down_observations

        box_down_min_seconds = self.box_down_min_seconds

        box_up_observations = self.box_up_observations

        box_heartbeat_stale_seconds = self.box_heartbeat_stale_seconds

        box_max_power_actions_per_day = self.box_max_power_actions_per_day

        box_power_wait_seconds = self.box_power_wait_seconds

        box_ticket_email = self.box_ticket_email

        box_rebuild_after_seconds = self.box_rebuild_after_seconds

        box_auto_rebuild = self.box_auto_rebuild

        site_actions_enabled = self.site_actions_enabled

        site_dry_run = self.site_dry_run

        site_max_episodes_per_day = self.site_max_episodes_per_day

        site_notify_customers = self.site_notify_customers

        site_plugin_rollback = self.site_plugin_rollback

        htaccess_enabled = self.htaccess_enabled

        htaccess_dry_run = self.htaccess_dry_run

        htaccess_limit_bytes = self.htaccess_limit_bytes

        htaccess_grace_hours = self.htaccess_grace_hours

        htaccess_max_suspensions_per_pass = self.htaccess_max_suspensions_per_pass

        turnstile_autoprotect_enabled = self.turnstile_autoprotect_enabled

        turnstile_new_sites_enabled = self.turnstile_new_sites_enabled

        turnstile_autoprotect_dry_run = self.turnstile_autoprotect_dry_run

        turnstile_held_threshold = self.turnstile_held_threshold

        turnstile_new_site_days = self.turnstile_new_site_days

        turnstile_pool_reserve = self.turnstile_pool_reserve

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        updated_by = self.updated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if box_actions_enabled is not UNSET:
            field_dict["boxActionsEnabled"] = box_actions_enabled
        if box_dry_run is not UNSET:
            field_dict["boxDryRun"] = box_dry_run
        if box_down_observations is not UNSET:
            field_dict["boxDownObservations"] = box_down_observations
        if box_down_min_seconds is not UNSET:
            field_dict["boxDownMinSeconds"] = box_down_min_seconds
        if box_up_observations is not UNSET:
            field_dict["boxUpObservations"] = box_up_observations
        if box_heartbeat_stale_seconds is not UNSET:
            field_dict["boxHeartbeatStaleSeconds"] = box_heartbeat_stale_seconds
        if box_max_power_actions_per_day is not UNSET:
            field_dict["boxMaxPowerActionsPerDay"] = box_max_power_actions_per_day
        if box_power_wait_seconds is not UNSET:
            field_dict["boxPowerWaitSeconds"] = box_power_wait_seconds
        if box_ticket_email is not UNSET:
            field_dict["boxTicketEmail"] = box_ticket_email
        if box_rebuild_after_seconds is not UNSET:
            field_dict["boxRebuildAfterSeconds"] = box_rebuild_after_seconds
        if box_auto_rebuild is not UNSET:
            field_dict["boxAutoRebuild"] = box_auto_rebuild
        if site_actions_enabled is not UNSET:
            field_dict["siteActionsEnabled"] = site_actions_enabled
        if site_dry_run is not UNSET:
            field_dict["siteDryRun"] = site_dry_run
        if site_max_episodes_per_day is not UNSET:
            field_dict["siteMaxEpisodesPerDay"] = site_max_episodes_per_day
        if site_notify_customers is not UNSET:
            field_dict["siteNotifyCustomers"] = site_notify_customers
        if site_plugin_rollback is not UNSET:
            field_dict["sitePluginRollback"] = site_plugin_rollback
        if htaccess_enabled is not UNSET:
            field_dict["htaccessEnabled"] = htaccess_enabled
        if htaccess_dry_run is not UNSET:
            field_dict["htaccessDryRun"] = htaccess_dry_run
        if htaccess_limit_bytes is not UNSET:
            field_dict["htaccessLimitBytes"] = htaccess_limit_bytes
        if htaccess_grace_hours is not UNSET:
            field_dict["htaccessGraceHours"] = htaccess_grace_hours
        if htaccess_max_suspensions_per_pass is not UNSET:
            field_dict["htaccessMaxSuspensionsPerPass"] = htaccess_max_suspensions_per_pass
        if turnstile_autoprotect_enabled is not UNSET:
            field_dict["turnstileAutoprotectEnabled"] = turnstile_autoprotect_enabled
        if turnstile_new_sites_enabled is not UNSET:
            field_dict["turnstileNewSitesEnabled"] = turnstile_new_sites_enabled
        if turnstile_autoprotect_dry_run is not UNSET:
            field_dict["turnstileAutoprotectDryRun"] = turnstile_autoprotect_dry_run
        if turnstile_held_threshold is not UNSET:
            field_dict["turnstileHeldThreshold"] = turnstile_held_threshold
        if turnstile_new_site_days is not UNSET:
            field_dict["turnstileNewSiteDays"] = turnstile_new_site_days
        if turnstile_pool_reserve is not UNSET:
            field_dict["turnstilePoolReserve"] = turnstile_pool_reserve
        if updated_at is not UNSET:
            field_dict["updatedAt"] = updated_at
        if updated_by is not UNSET:
            field_dict["updatedBy"] = updated_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        box_actions_enabled = d.pop("boxActionsEnabled", UNSET)

        box_dry_run = d.pop("boxDryRun", UNSET)

        box_down_observations = d.pop("boxDownObservations", UNSET)

        box_down_min_seconds = d.pop("boxDownMinSeconds", UNSET)

        box_up_observations = d.pop("boxUpObservations", UNSET)

        box_heartbeat_stale_seconds = d.pop("boxHeartbeatStaleSeconds", UNSET)

        box_max_power_actions_per_day = d.pop("boxMaxPowerActionsPerDay", UNSET)

        box_power_wait_seconds = d.pop("boxPowerWaitSeconds", UNSET)

        box_ticket_email = d.pop("boxTicketEmail", UNSET)

        box_rebuild_after_seconds = d.pop("boxRebuildAfterSeconds", UNSET)

        box_auto_rebuild = d.pop("boxAutoRebuild", UNSET)

        site_actions_enabled = d.pop("siteActionsEnabled", UNSET)

        site_dry_run = d.pop("siteDryRun", UNSET)

        site_max_episodes_per_day = d.pop("siteMaxEpisodesPerDay", UNSET)

        site_notify_customers = d.pop("siteNotifyCustomers", UNSET)

        site_plugin_rollback = d.pop("sitePluginRollback", UNSET)

        htaccess_enabled = d.pop("htaccessEnabled", UNSET)

        htaccess_dry_run = d.pop("htaccessDryRun", UNSET)

        htaccess_limit_bytes = d.pop("htaccessLimitBytes", UNSET)

        htaccess_grace_hours = d.pop("htaccessGraceHours", UNSET)

        htaccess_max_suspensions_per_pass = d.pop("htaccessMaxSuspensionsPerPass", UNSET)

        turnstile_autoprotect_enabled = d.pop("turnstileAutoprotectEnabled", UNSET)

        turnstile_new_sites_enabled = d.pop("turnstileNewSitesEnabled", UNSET)

        turnstile_autoprotect_dry_run = d.pop("turnstileAutoprotectDryRun", UNSET)

        turnstile_held_threshold = d.pop("turnstileHeldThreshold", UNSET)

        turnstile_new_site_days = d.pop("turnstileNewSiteDays", UNSET)

        turnstile_pool_reserve = d.pop("turnstilePoolReserve", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updatedAt", UNSET))

        updated_by = d.pop("updatedBy", UNSET)

        self_heal_policy = cls(
            box_actions_enabled=box_actions_enabled,
            box_dry_run=box_dry_run,
            box_down_observations=box_down_observations,
            box_down_min_seconds=box_down_min_seconds,
            box_up_observations=box_up_observations,
            box_heartbeat_stale_seconds=box_heartbeat_stale_seconds,
            box_max_power_actions_per_day=box_max_power_actions_per_day,
            box_power_wait_seconds=box_power_wait_seconds,
            box_ticket_email=box_ticket_email,
            box_rebuild_after_seconds=box_rebuild_after_seconds,
            box_auto_rebuild=box_auto_rebuild,
            site_actions_enabled=site_actions_enabled,
            site_dry_run=site_dry_run,
            site_max_episodes_per_day=site_max_episodes_per_day,
            site_notify_customers=site_notify_customers,
            site_plugin_rollback=site_plugin_rollback,
            htaccess_enabled=htaccess_enabled,
            htaccess_dry_run=htaccess_dry_run,
            htaccess_limit_bytes=htaccess_limit_bytes,
            htaccess_grace_hours=htaccess_grace_hours,
            htaccess_max_suspensions_per_pass=htaccess_max_suspensions_per_pass,
            turnstile_autoprotect_enabled=turnstile_autoprotect_enabled,
            turnstile_new_sites_enabled=turnstile_new_sites_enabled,
            turnstile_autoprotect_dry_run=turnstile_autoprotect_dry_run,
            turnstile_held_threshold=turnstile_held_threshold,
            turnstile_new_site_days=turnstile_new_site_days,
            turnstile_pool_reserve=turnstile_pool_reserve,
            updated_at=updated_at,
            updated_by=updated_by,
        )

        self_heal_policy.additional_properties = d
        return self_heal_policy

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
