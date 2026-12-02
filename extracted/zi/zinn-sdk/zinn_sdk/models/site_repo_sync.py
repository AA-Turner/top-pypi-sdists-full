from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_repo_sync_state import SiteRepoSyncState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_repo_sync_run import SiteRepoSyncRun


T = TypeVar("T", bound="SiteRepoSync")


@_attrs_define
class SiteRepoSync:
    """A site's two-way git sync — the settings, where it stands, and its recent runs. Every field that means "never" is
    null rather than a zero or an empty string, because "enabled but never run" is the diagnostic that tells a customer
    their token is scoped wrong and it is invisible from anywhere else.

        Attributes:
            site_id (UUID):
            enabled (bool): Whether the customer has switched two-way sync on.
            available (bool): Whether it is permitted at all — true only once the customer has connected their OWN git
                account. False here makes `enabled` irrelevant; the engine will not sync either way.
            state (SiteRepoSyncState): `unsupported` is TERMINAL and is not a failure either: the site is served from its
                repository, so there are no separate files on our side to push back. It leaves the sweep's rotation rather than
                being retried, and rejoins if the site's hosting changes.

                `conflict` and `adopt` are HELD, not failed — the sync stopped on purpose and is waiting for the customer to
                choose a side.
            runs (list[SiteRepoSyncRun]): The most recent runs, newest first. Includes the no-ops.
            unavailable_reason (None | str | Unset): A sentence the customer reads when `available` is false. Null when it
                is available.
            subdir (str | Unset): Which directory of the site syncs. Empty means the whole document root.
            branch (str | Unset):
            repository (None | str | Unset): `owner/repo`, or null when no repository is connected.
            conflict_commit (None | str | Unset): The commit in the repository that we have not seen — the one the customer
                needs to look at before choosing. Null unless held.
            last_sync_at (datetime.datetime | None | Unset):
            last_sync_note (None | str | Unset):
    """

    site_id: UUID
    enabled: bool
    available: bool
    state: SiteRepoSyncState
    runs: list[SiteRepoSyncRun]
    unavailable_reason: None | str | Unset = UNSET
    subdir: str | Unset = UNSET
    branch: str | Unset = UNSET
    repository: None | str | Unset = UNSET
    conflict_commit: None | str | Unset = UNSET
    last_sync_at: datetime.datetime | None | Unset = UNSET
    last_sync_note: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        enabled = self.enabled

        available = self.available

        state = self.state.value

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        unavailable_reason: None | str | Unset
        if isinstance(self.unavailable_reason, Unset):
            unavailable_reason = UNSET
        else:
            unavailable_reason = self.unavailable_reason

        subdir = self.subdir

        branch = self.branch

        repository: None | str | Unset
        if isinstance(self.repository, Unset):
            repository = UNSET
        else:
            repository = self.repository

        conflict_commit: None | str | Unset
        if isinstance(self.conflict_commit, Unset):
            conflict_commit = UNSET
        else:
            conflict_commit = self.conflict_commit

        last_sync_at: None | str | Unset
        if isinstance(self.last_sync_at, Unset):
            last_sync_at = UNSET
        elif isinstance(self.last_sync_at, datetime.datetime):
            last_sync_at = self.last_sync_at.isoformat()
        else:
            last_sync_at = self.last_sync_at

        last_sync_note: None | str | Unset
        if isinstance(self.last_sync_note, Unset):
            last_sync_note = UNSET
        else:
            last_sync_note = self.last_sync_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "enabled": enabled,
                "available": available,
                "state": state,
                "runs": runs,
            }
        )
        if unavailable_reason is not UNSET:
            field_dict["unavailable_reason"] = unavailable_reason
        if subdir is not UNSET:
            field_dict["subdir"] = subdir
        if branch is not UNSET:
            field_dict["branch"] = branch
        if repository is not UNSET:
            field_dict["repository"] = repository
        if conflict_commit is not UNSET:
            field_dict["conflict_commit"] = conflict_commit
        if last_sync_at is not UNSET:
            field_dict["last_sync_at"] = last_sync_at
        if last_sync_note is not UNSET:
            field_dict["last_sync_note"] = last_sync_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_repo_sync_run import SiteRepoSyncRun  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        enabled = d.pop("enabled")

        available = d.pop("available")

        state = SiteRepoSyncState(d.pop("state"))

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = SiteRepoSyncRun.from_dict(runs_item_data)

            runs.append(runs_item)

        def _parse_unavailable_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        unavailable_reason = _parse_unavailable_reason(d.pop("unavailable_reason", UNSET))

        subdir = d.pop("subdir", UNSET)

        branch = d.pop("branch", UNSET)

        def _parse_repository(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        repository = _parse_repository(d.pop("repository", UNSET))

        def _parse_conflict_commit(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        conflict_commit = _parse_conflict_commit(d.pop("conflict_commit", UNSET))

        def _parse_last_sync_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sync_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_sync_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_sync_at = _parse_last_sync_at(d.pop("last_sync_at", UNSET))

        def _parse_last_sync_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        last_sync_note = _parse_last_sync_note(d.pop("last_sync_note", UNSET))

        site_repo_sync = cls(
            site_id=site_id,
            enabled=enabled,
            available=available,
            state=state,
            runs=runs,
            unavailable_reason=unavailable_reason,
            subdir=subdir,
            branch=branch,
            repository=repository,
            conflict_commit=conflict_commit,
            last_sync_at=last_sync_at,
            last_sync_note=last_sync_note,
        )

        site_repo_sync.additional_properties = d
        return site_repo_sync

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
