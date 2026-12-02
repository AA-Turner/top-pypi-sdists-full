from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_repo_sync_run_direction import SiteRepoSyncRunDirection
from ..models.site_repo_sync_run_state import SiteRepoSyncRunState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteRepoSyncRun")


@_attrs_define
class SiteRepoSyncRun:
    """One sync run. Recorded for every run, including refusals and no-ops.

    Attributes:
        id (UUID):
        direction (SiteRepoSyncRunDirection):
        state (SiteRepoSyncRunState):
        changed (int): How many paths moved. Zero with `state: synced` means "checked, nothing had changed" — the
            commonest run, and stored rather than skipped so a live sync and a dead one do not look identical.
        created_at (datetime.datetime):
        commit (None | str | Unset):
        remote_commit (None | str | Unset):
        note (None | str | Unset):
    """

    id: UUID
    direction: SiteRepoSyncRunDirection
    state: SiteRepoSyncRunState
    changed: int
    created_at: datetime.datetime
    commit: None | str | Unset = UNSET
    remote_commit: None | str | Unset = UNSET
    note: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        direction = self.direction.value

        state = self.state.value

        changed = self.changed

        created_at = self.created_at.isoformat()

        commit: None | str | Unset
        if isinstance(self.commit, Unset):
            commit = UNSET
        else:
            commit = self.commit

        remote_commit: None | str | Unset
        if isinstance(self.remote_commit, Unset):
            remote_commit = UNSET
        else:
            remote_commit = self.remote_commit

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "direction": direction,
                "state": state,
                "changed": changed,
                "created_at": created_at,
            }
        )
        if commit is not UNSET:
            field_dict["commit"] = commit
        if remote_commit is not UNSET:
            field_dict["remote_commit"] = remote_commit
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        direction = SiteRepoSyncRunDirection(d.pop("direction"))

        state = SiteRepoSyncRunState(d.pop("state"))

        changed = d.pop("changed")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_commit(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        commit = _parse_commit(d.pop("commit", UNSET))

        def _parse_remote_commit(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        remote_commit = _parse_remote_commit(d.pop("remote_commit", UNSET))

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        site_repo_sync_run = cls(
            id=id,
            direction=direction,
            state=state,
            changed=changed,
            created_at=created_at,
            commit=commit,
            remote_commit=remote_commit,
            note=note,
        )

        site_repo_sync_run.additional_properties = d
        return site_repo_sync_run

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
