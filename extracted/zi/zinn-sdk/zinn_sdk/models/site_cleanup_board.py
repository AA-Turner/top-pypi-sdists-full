from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cleanup_board_deletions import SiteCleanupBoardDeletions
    from ..models.site_cleanup_board_dry_run_item import SiteCleanupBoardDryRunItem
    from ..models.site_cleanup_board_scheduled_item import SiteCleanupBoardScheduledItem
    from ..models.site_cleanup_board_trial_dry_run import SiteCleanupBoardTrialDryRun


T = TypeVar("T", bound="SiteCleanupBoard")


@_attrs_define
class SiteCleanupBoard:
    """s1014 L22 (`docs/1066` §8) — the abandoned-site clean-up board.

    Attributes:
        enabled (bool):
        trial_purge_live (bool): P1-073: the unpaid-trial deletion is live (false = dry run; warns and deletes nothing).
        trial_keep_days (int): Full days between the SENT warning e-mail and the deletion (7).
        trial_dry_run (SiteCleanupBoardTrialDryRun): Counts over the exact selection the unpaid-trial deletion would
            warn, then delete, if it went live now (ids: `manage.py site_cleanup_dry_run --trials`). Never selected: an org
            that ever had a subscription or paid anything above zero, a staff org, the protected org ids, a held site
            (quarantined, restricted, malware-suspended, open abuse report, or, ruling B, online although the trial ended
            unpaid or acted on by staff after it ended: those are never warned or deleted and are counted in
            `needs_decision_sites`).
        extend_days (int): Days one "extend" adds (30).
        dry_run (list[SiteCleanupBoardDryRunItem]):
        scheduled (list[SiteCleanupBoardScheduledItem]):
        deletions (SiteCleanupBoardDeletions):
        changed_by (str | Unset):
        changed_at (datetime.datetime | None | Unset):
    """

    enabled: bool
    trial_purge_live: bool
    trial_keep_days: int
    trial_dry_run: SiteCleanupBoardTrialDryRun
    extend_days: int
    dry_run: list[SiteCleanupBoardDryRunItem]
    scheduled: list[SiteCleanupBoardScheduledItem]
    deletions: SiteCleanupBoardDeletions
    changed_by: str | Unset = UNSET
    changed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        trial_purge_live = self.trial_purge_live

        trial_keep_days = self.trial_keep_days

        trial_dry_run = self.trial_dry_run.to_dict()

        extend_days = self.extend_days

        dry_run = []
        for dry_run_item_data in self.dry_run:
            dry_run_item = dry_run_item_data.to_dict()
            dry_run.append(dry_run_item)

        scheduled = []
        for scheduled_item_data in self.scheduled:
            scheduled_item = scheduled_item_data.to_dict()
            scheduled.append(scheduled_item)

        deletions = self.deletions.to_dict()

        changed_by = self.changed_by

        changed_at: None | str | Unset
        if isinstance(self.changed_at, Unset):
            changed_at = UNSET
        elif isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "trial_purge_live": trial_purge_live,
                "trial_keep_days": trial_keep_days,
                "trial_dry_run": trial_dry_run,
                "extend_days": extend_days,
                "dry_run": dry_run,
                "scheduled": scheduled,
                "deletions": deletions,
            }
        )
        if changed_by is not UNSET:
            field_dict["changed_by"] = changed_by
        if changed_at is not UNSET:
            field_dict["changed_at"] = changed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cleanup_board_deletions import SiteCleanupBoardDeletions  # noqa: PLC0415
        from ..models.site_cleanup_board_dry_run_item import SiteCleanupBoardDryRunItem  # noqa: PLC0415
        from ..models.site_cleanup_board_scheduled_item import SiteCleanupBoardScheduledItem  # noqa: PLC0415
        from ..models.site_cleanup_board_trial_dry_run import SiteCleanupBoardTrialDryRun  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        trial_purge_live = d.pop("trial_purge_live")

        trial_keep_days = d.pop("trial_keep_days")

        trial_dry_run = SiteCleanupBoardTrialDryRun.from_dict(d.pop("trial_dry_run"))

        extend_days = d.pop("extend_days")

        dry_run = []
        _dry_run = d.pop("dry_run")
        for dry_run_item_data in _dry_run:
            dry_run_item = SiteCleanupBoardDryRunItem.from_dict(dry_run_item_data)

            dry_run.append(dry_run_item)

        scheduled = []
        _scheduled = d.pop("scheduled")
        for scheduled_item_data in _scheduled:
            scheduled_item = SiteCleanupBoardScheduledItem.from_dict(scheduled_item_data)

            scheduled.append(scheduled_item)

        deletions = SiteCleanupBoardDeletions.from_dict(d.pop("deletions"))

        changed_by = d.pop("changed_by", UNSET)

        def _parse_changed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        changed_at = _parse_changed_at(d.pop("changed_at", UNSET))

        site_cleanup_board = cls(
            enabled=enabled,
            trial_purge_live=trial_purge_live,
            trial_keep_days=trial_keep_days,
            trial_dry_run=trial_dry_run,
            extend_days=extend_days,
            dry_run=dry_run,
            scheduled=scheduled,
            deletions=deletions,
            changed_by=changed_by,
            changed_at=changed_at,
        )

        site_cleanup_board.additional_properties = d
        return site_cleanup_board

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
