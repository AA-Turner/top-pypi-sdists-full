from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCleanupBoardTrialDryRun")


@_attrs_define
class SiteCleanupBoardTrialDryRun:
    """Counts over the exact selection the unpaid-trial deletion would warn, then delete, if it went live now (ids:
    `manage.py site_cleanup_dry_run --trials`). Never selected: an org that ever had a subscription or paid anything
    above zero, a staff org, the protected org ids, a held site (quarantined, restricted, malware-suspended, open abuse
    report, or, ruling B, online although the trial ended unpaid or acted on by staff after it ended: those are never
    warned or deleted and are counted in `needs_decision_sites`).

        Attributes:
            trials (int):
            sites (int):
            backups (int): Stored backups of those sites.
            keep_days (int):
            ended_keep_days_ago_trials (int):
            ended_keep_days_ago_sites (int):
            ended_keep_days_ago_backups (int):
            held_sites (int | Unset): Live trial sites held (never warned or deleted).
            needs_decision_sites (int | Unset): Held sites a person must decide on (online, or staff acted after the trial
                ended).
    """

    trials: int
    sites: int
    backups: int
    keep_days: int
    ended_keep_days_ago_trials: int
    ended_keep_days_ago_sites: int
    ended_keep_days_ago_backups: int
    held_sites: int | Unset = UNSET
    needs_decision_sites: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trials = self.trials

        sites = self.sites

        backups = self.backups

        keep_days = self.keep_days

        ended_keep_days_ago_trials = self.ended_keep_days_ago_trials

        ended_keep_days_ago_sites = self.ended_keep_days_ago_sites

        ended_keep_days_ago_backups = self.ended_keep_days_ago_backups

        held_sites = self.held_sites

        needs_decision_sites = self.needs_decision_sites

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trials": trials,
                "sites": sites,
                "backups": backups,
                "keep_days": keep_days,
                "ended_keep_days_ago_trials": ended_keep_days_ago_trials,
                "ended_keep_days_ago_sites": ended_keep_days_ago_sites,
                "ended_keep_days_ago_backups": ended_keep_days_ago_backups,
            }
        )
        if held_sites is not UNSET:
            field_dict["held_sites"] = held_sites
        if needs_decision_sites is not UNSET:
            field_dict["needs_decision_sites"] = needs_decision_sites

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        trials = d.pop("trials")

        sites = d.pop("sites")

        backups = d.pop("backups")

        keep_days = d.pop("keep_days")

        ended_keep_days_ago_trials = d.pop("ended_keep_days_ago_trials")

        ended_keep_days_ago_sites = d.pop("ended_keep_days_ago_sites")

        ended_keep_days_ago_backups = d.pop("ended_keep_days_ago_backups")

        held_sites = d.pop("held_sites", UNSET)

        needs_decision_sites = d.pop("needs_decision_sites", UNSET)

        site_cleanup_board_trial_dry_run = cls(
            trials=trials,
            sites=sites,
            backups=backups,
            keep_days=keep_days,
            ended_keep_days_ago_trials=ended_keep_days_ago_trials,
            ended_keep_days_ago_sites=ended_keep_days_ago_sites,
            ended_keep_days_ago_backups=ended_keep_days_ago_backups,
            held_sites=held_sites,
            needs_decision_sites=needs_decision_sites,
        )

        site_cleanup_board_trial_dry_run.additional_properties = d
        return site_cleanup_board_trial_dry_run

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
